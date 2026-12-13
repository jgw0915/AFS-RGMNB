"""Read-only dependency, fingerprint and sparse CPU smoke check."""
from importlib.metadata import version
from pathlib import Path
import os
import platform
import shutil
import struct
import sys

for variable in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
from scipy.sparse import csr_matrix
import sklearn
import psutil
from threadpoolctl import threadpool_info
from afs_rgmnb.experiments.datasets import file_sha256

ROOT = Path(__file__).resolve().parents[1]


def main():
    lock = ROOT/"requirements-phase-c-desktop.txt"
    requested = dict(line.split("==") for line in lock.read_text().splitlines()
                     if line and not line.startswith("#"))
    actual = {name:version(name) for name in requested}
    if sys.version_info[:2]!=(3,12) or struct.calcsize("P")!=8 or actual!=requested:
        raise SystemExit(f"Desktop lock mismatch: {sys.version}, {actual}")
    X = csr_matrix([[2.,0.,3.],[0.,5.,0.]])
    weights = np.array([[1.,2.],[3.,4.],[5.,6.]])
    np.testing.assert_array_equal(X@weights,[[17.,22.],[15.,20.]])
    pools = threadpool_info()
    if not pools or any(r["num_threads"]!=1 for r in pools):
        raise SystemExit("Unexpected native thread configuration")
    memory = psutil.virtual_memory()
    print("Host",platform.platform(),"CPU",platform.processor(),psutil.cpu_count(False),psutil.cpu_count())
    print("Memory total / available bytes",memory.total,memory.available)
    print("Repository drive free bytes",shutil.disk_usage(ROOT).free)
    print("Python",sys.executable,sys.version)
    print("Packages",actual)
    print("Thread pools",pools)
    print("SHA-256 dependency lock",file_sha256(lock))
    print("SHA-256 training manifest",file_sha256(ROOT/"configs/experiments/phase_c_training_pools.json"))
    print("Sparse float64 smoke passed")


if __name__ == "__main__":
    main()
