# Desktop commands and configuration schema

Run from the repository root in PowerShell. Use the Python interpreter with the data reader installed. The Phase B scheduler requires psutil. The reference sampler and sequential execution are the defaults. The scheduler sets all three numerical thread variables to one before importing dependencies.

```powershell
$py = 'C:/Program Files/Python312/python.exe'
$report = 'reports/phase-b-scalability-readiness'
$pilot = Join-Path $report 'approved_pilot_candidates.csv'
& $py scripts/generate_phase_b_schedules.py
& $py scripts/run_phase_b.py plan --dataset 20news --schedule $pilot
& $py scripts/run_phase_b.py execute --dataset 20news --schedule $pilot --select pilot-00001 --units 101 --minutes 3 --memory-mib 3072 --output outputs/phase-b-demo
& $py scripts/run_phase_b.py aggregate --output outputs/phase-b-demo
```

The execute line also resumes that case. Change resource flags such as minutes, workers and memory without changing its identity. Keep mode, code, data, sampler, fitness, seed and units identical. An explicit selection is required for CSV execution. The inventory generator writes CSV files and exits. Status `candidate` indicates a configuration for review regardless of the CSV filename.

A single explicit configuration can be planned with `--config configs/experiments/ncbi_lsu_family_20261130_v1.json` and `--dataset lsu`. To execute it, use the same arguments with `execute`. The two frozen JSONs define the schema: `dataset`, source and fingerprint fields, `adaptive` (AdaptiveConfig), `pso` (PSOConfig), and `cv` (fold count, seed, search fraction and split protocol). In training mode the source and partition fields must match the dataset's frozen config. The job draws only from fold 0's saved fit/search row indices and makes a new group-disjoint 60/20/20 division for partition seeds 101 and 102. With `--seed`, the swarm root can be overridden. Training fixes the feature seed at 42. Explicit outer mode uses the root seed in the JSON for outer splits and old two-stage seed derivation. Outer mode is for a prespecified frozen replay or a separately approved evaluation. The historical outer folds have already been examined.

Schedule columns use unique `id`, optional seed, Np, G, L, Tmax, Imax, m and vmax. The last seven override only the corresponding appendix parameters. All other settings inherit the supplied JSON. A blank cell inherits its default. `--sampler race` chooses distributionally equivalent feature draws with a new seeded sequence. `--fitness reference` uses the old checked scorer within compact retention. For the full detailed historical API, use `scripts/run_revised_cv.py` or `experiments.pso_search.optimize_selected_subspaces`.

```powershell
& $py scripts/benchmark_phase_b.py --trial 20news prepared 50 128 3 5 4
& $py scripts/benchmark_phase_b.py --parallel
& $py scripts/benchmark_phase_b.py --replay 20news
& $py scripts/benchmark_phase_b.py --replay lsu
# A frozen one-fold scheduler regression
& $py scripts/run_phase_b.py execute --dataset 20news --mode outer --units 0 --output outputs/phase-b-outer-replay
```

The `--trial` numbers are Np, m, G, Imax and Tmax. Benchmark Tmax=0 uses fixed engineering feature selections. The default benchmark command runs the bounded ladder under its resource checks. Timings and replay receipts go under ignored `outputs/phase-b-benchmarks/`. Use a separate checkout or clean benchmark receipt location for new measurements after changing code. The attached tables capture the original measurements.

The full inventory has 10,240 points per dataset. The staged inventories contain 34 deduplicated one-factor points, eight interaction points and 14 pilot rows (two engineering and twelve training-side replications). The scheduler prints the estimated memory, maximum fitted candidates and maximum PSO calls before executing. Larger schedules are held by Gates E and F. [Acceptance gates](scale_up_readiness_decision.md)
