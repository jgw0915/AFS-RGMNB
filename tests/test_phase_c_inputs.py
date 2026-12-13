"""Test allowlist integrity and training-only access without private fixtures."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.phase_c_inputs import verified_rows


class PhaseCPoolTests(TestCase):
    def test_loads_only_disjoint_integer_fit_and_search_rows(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for record, valid in (
                ({"fit":[6,1],"search":[2,3]}, True),
                ({"fit":[0,1],"search":[1,2]}, False),
                ({"fit":[0,1],"search":[2,7]}, False),
                ({"fit":[0,1],"search":[2,3],"test":[4,5]}, False),
                ({"fit":[0.,1.],"search":[2,3]}, False),
            ):
                raw = json.dumps(record).encode()
                (root/"pool.json").write_bytes(raw)
                pool = {"path":"pool.json","sha256":hashlib.sha256(raw).hexdigest()}
                if valid:
                    self.assertEqual(verified_rows(pool,root,7).tolist(),[6,1,2,3])
                else:
                    with self.assertRaises(ValueError):
                        verified_rows(pool,root,7)
                with self.assertRaisesRegex(ValueError,"SHA-256"):
                    verified_rows(dict(pool,sha256="wrong"),root,7)
