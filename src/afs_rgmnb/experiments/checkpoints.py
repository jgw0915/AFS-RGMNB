"""Phase B atomic receipts and scheduler lock, usable before numerical imports."""
from contextlib import contextmanager
import hashlib
import json
import os
from tempfile import NamedTemporaryFile
from time import perf_counter


@contextmanager
def run_lock(directory):
    """Prevent concurrent schedulers from writing the same output, including after crashes."""
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()


class Checkpoints:
    def __init__(self, directory, identity):
        self.directory = directory
        self.identity = fingerprint(identity)
        self.serialization_seconds = 0.

    def read(self, key):
        path = self.directory / f"{key}.json"
        if not path.exists():
            return None
        record = json.loads(path.read_bytes())
        body = record["body"]
        if (body["identity"] != self.identity or body["key"] != key
                or fingerprint(body) != record["sha256"]):
            raise ValueError(f"Checkpoint integrity or identity mismatch: {path}")
        return body["payload"]

    def write(self, key, payload):
        start = perf_counter()
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / f"{key}.json"
        body = dict(identity=self.identity, key=key, payload=payload)
        with NamedTemporaryFile(dir=self.directory, suffix=".tmp", delete=False) as stream:
            temp = stream.name
            try:
                stream.write(canonical(dict(body=body, sha256=fingerprint(body))))
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                stream.close()
                os.unlink(temp)
                raise
        os.replace(temp, path)
        self.serialization_seconds += perf_counter() - start
