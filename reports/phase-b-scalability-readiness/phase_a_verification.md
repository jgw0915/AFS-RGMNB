# Phase A publication receipt

The checkout was clean at `7b084a6dfb072d86fe336310a26812edfd5b1d60`, descended from verified main `b28d72b7ea11189c06b921cd2cb778de93ed7dd3`. The diff contained eleven derived reports, two scripts, one test module and one simulation tool. The staged inventory was empty. The Phase A commits are:

- `6ce3717855dfc4e4f242d046ce2cd77b724d56a4` froze the protocol.
- `20cd35fe381ebeca3715b8d10a091c08cc05310c` implemented diagnostics and tests.
- `7b084a6dfb072d86fe336310a26812edfd5b1d60` recorded the results.

The case validator confirmed **72 real-data cases, 216 swarms, two development partitions per dataset (101, 102), three paired seeds (42, 43, 44)**. The simulation table contained 72 cells with 800 trials each, or 57,600 trials. The ten-update mean paired validation differences were −0.9361 percentage points on 20News and +2.4668 on LSU. Each case's features, initial population digests, evaluation budgets and matched control curves passed the table generator's checks. An unrelated UTF-16 fingerprint receipt from the earlier session had been written into the case directory. Moving it to `outputs/phase-a-thesis-fingerprints.json` restored the case-only inventory. The runner then exited successfully without launching a new case. At the Phase A revision, Python 3.12.7 passed 139 tests and matched 13 thesis fingerprints.

The remote branch was published and verified by Git at `7b084a6dfb072d86fe336310a26812edfd5b1d60`. The Phase B branch starts at that exact commit. Use the Phase A revision when checking its case signatures, which cover the production module files. [Published Phase A branch](https://github.com/jgw0915/AFS-RGMNB/tree/experiment/pso-effectiveness-phase-a)
