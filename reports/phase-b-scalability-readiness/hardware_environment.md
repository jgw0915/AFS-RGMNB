# Desktop measurement environment

| Item | Observed |
|---|---|
| OS | Windows 11 Enterprise, 10.0.26200, x64 |
| CPU | Intel Core Ultra 5 225, 10 cores and 10 logical processors |
| RAM | 15.72 GiB visible, 4.08 GiB free at initial inspection. Availability changed during the session. |
| Storage | C: approximately 541 GiB free at initial inspection |
| Display hardware | NVIDIA GeForce RTX 5060 Ti, 16,311 MiB reported by NVIDIA. CPU benchmark kernels did not use it. |
| Interpreter | C:/Program Files/Python312/python.exe, Python 3.12.7, 64-bit |
| Packages | NumPy 2.4.3, SciPy 1.17.1, scikit-learn 1.9.0, NLTK 3.9.2, psutil 7.2.2, threadpoolctl 3.6.0 |
| Native libraries | NumPy OpenBLAS 0.3.31.dev, SciPy OpenBLAS 0.3.30, Microsoft OpenMP runtime. Both BLAS libraries reported Haswell dispatch. |
| Thread settings | OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and MKL_NUM_THREADS set to 1. All three loaded thread pools reported one thread in the scheduler receipt. |

The isolated loader and dataset measurements used Python 3.12.7. Python 3.10 was absent from the desktop launcher. The software uses the 3.10 language/API level, and the Phase B deployment adds psutil to the existing numerical pins. The lab CPU, OS edition/build, available memory, free output storage, existing interpreter/wheels and execution permissions still need local verification. [Read-only inspection](../../scripts/inspect_phase_b_host.ps1)
