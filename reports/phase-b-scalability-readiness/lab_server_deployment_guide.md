# Laboratory deployment procedure

Server access and the actual OS, CPU, free memory and storage remain unverified. Run the read-only probe locally on the lab server. Microsoft identifies Windows Server 2012 as the Windows 8 generation (6.2) and 2012 R2 as the 8.1 generation (6.3). CPython 3.10 documents Windows 8.1 and later support. A confirmed 6.2 installation is outside that documented platform baseline. With 6.3, verify the exact 64-bit interpreter and native wheel imports before use. [CPython platform documentation](https://docs.python.org/3.10/using/windows.html) · [Microsoft version table](https://learn.microsoft.com/en-us/windows/win32/sysinfo/operating-system-version)

Transfer the reviewed Git commit using an authorized private channel, e.g. a local `git bundle create phase-b.bundle refactor/phase-b-scalable-experiments`. Clone it or fetch it into a clean checkout. Keep the sibling Master-Thesis available read-only when reproducing fingerprint validation. Set up a per-user environment on a supported host.

```powershell
py -3.10 -m venv .venv-phase-b
$py = '.\.venv-phase-b\Scripts\python.exe'
& $py -m pip install --only-binary=:all: -r requirements-phase-b.txt
& $py -m pip install -e . --no-deps
& $py -m pip check
& .\scripts\inspect_phase_b_host.ps1 -Python $py
& $py -m unittest discover -s tests -v
& $py tools/check_thesis_spec.py
```

If a native import fails or approved wheels are unavailable, record the exception and exact OS/build. Use another approved supported host. Avoid system-wide changes on the shared server. Python 3.10 with pinned packages can yield different grouped splits from the desktop stack, so verify split receipts for comparisons. Checkpoints bind software and platform identity and are intended to resume in the environment that produced them.

If lab policy requires signed scripts, have the probe reviewed or signed through the lab's normal process. The desktop probe passed in a local child PowerShell process with `RemoteSigned` for that process only.

## Private transfer manifest

| File, with original repository-relative path | SHA-256 |
|---|---|
| Preserved document count file at the `source_path` of `configs/experiments/20news_20261130_v1.json` | 2f18b7b11c294dda1d716988f38a4c1184c0344c1eec73ad0f510d0a887b1528 |
| `data/raw/2026-11-30/ncbi/fungi.28SrRNA.fna.gz` | eb0ebac765daf27416b051b7600338a14768c62d94005a12c6975671f0c458a3 |
| `data/extracted/2026-11-30/ncbi-family/taxonomy.tsv` | fd9c10ccf77035bb5303c955d488285b332fd5f86e71d10518d5b5bfd8e1199d |
| `data/extracted/2026-11-30/ncbi-family/population.txt` | e4d0f92aa80ef716a50e507bcaa3507f9f7e9c21cf163ae235461dc727d33e7e |
| `outputs/reproduction-20261130-corrected-a860eb6/20news/fold_00/fold.npz` | 009fb356f88efe908171957ae2bb7ad31397ae9160d0a2eab6c146bf2d37960d |
| `outputs/reproduction-20261130-corrected-a860eb6/lsu/fold_00/fold.npz` | 626488d8c64c63b0df84796f7d22454a95ce1c383767357fe8eb6a6c3107cdbb |

The last two files support training-mode row allowlists. They contain private research outputs and require private transfer with restricted access. Outer execution computes the frozen splits from the inputs. Full archive replay also needs the other saved fold files and model/metric artifacts. Check every received path with `Get-FileHash -Algorithm SHA256 -LiteralPath $file` and compare to this table. The runner repeats verification before reusing a checkpoint.

```powershell
$pilot = 'reports/phase-b-scalability-readiness/approved_pilot_candidates.csv'
& $py scripts/run_phase_b.py plan --dataset 20news --schedule $pilot --select pilot-00001 --units 101
& $py scripts/run_phase_b.py execute --dataset 20news --schedule $pilot --select pilot-00001 --units 101 --workers 1 --minutes 10 --memory-mib 3072 --output outputs/lab-smoke
& $py scripts/run_phase_b.py aggregate --output outputs/lab-smoke
& $py scripts/benchmark_phase_b.py --trial lsu prepared 50 128 1 1 0
```

Repeat the execution command to resume. Inspect the actual worker peak and validate results with the intended lab environment before adjusting admission or concurrency. Keep all runtime artifacts under ignored outputs or transferred privately.
