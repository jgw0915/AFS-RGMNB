# November 30 experiment validation

Both datasets completed five distinct outer test folds under frozen provisional protocols. Accuracy is the primary metric. The summary uses the unweighted fold mean and population SD. Pooled correct/test counts are retained separately because test fold sizes differ.

| Dataset | Target | AFS-RGMNB mean ± population SD | Correct / evaluated | Pooled | Mean build per fold |
|---|---|---:|---:|---:|---:|
| Preserved 20Newsgroups | 20 original topic labels | 9.17% ± 0.52 pp | 1,727 / 18,828 | 9.17% | 3.93 s |
| NCBI RefSeq Fungal LSU, provisional | 169 Family TaxIDs | 4.07% ± 1.28 pp | 321 / 9,103 | 3.53% | 8.59 s |

| Control, mean Dtest accuracy | 20Newsgroups | RefSeq LSU |
|---|---:|---:|
| Dfit majority class | 5.31% | 1.55% |
| Full-feature fitted MNB | 86.74% | 72.93% |
| Fitted MNB vote on stopping-round subspaces | 44.78% | 73.10% |
| Best-initial-particle vote | 8.89% | 1.78% |
| Equal-budget independent random-search vote | 9.53% | 3.41% |
| Final AFS-RGMNB vote | 9.17% | 4.07% |

The initial-particle control takes the best initial particle by Dsearch fitness separately in each swarm. Independent random search starts with the same initial particles, uses the same Dsearch fitness, and spends exactly the remaining number of PSO fitness calls on independent normalized draws. The fitted models use Dfit counts, alpha 1 and empirical priors. The majority control uses Dfit class counts. All predictions use the same Dtest rows, fit-derived feature columns and class mapping. These comparisons show the measured gap between fitted and randomly generated parameters. The opposite ordering of PSO and equal-budget random search across the two sources supplies no consistent improvement claim.

## Protocol and model isolation

- 20News uses every row in the preserved senior count file. Source inventory is 18,828 rows, 20 classes, 83,635 declared columns and 83,415 observed columns. Ordered, canonical identical count vectors are grouped. The original documents, preprocessing vocabulary and Message-IDs are unavailable to this run, so upstream leakage and near-duplicate messages remain possible.
- LSU uses the official 2026-11-24 RefSeq target-loci release, exact accession/sequence matches to the paired GenBank file and a separately fingerprinted official taxonomy snapshot. The provisional subset retains any Family with at least five class-pure linked groups and all records with that Family label. The group definition and exclusions are in [the taxonomy audit](dna_taxonomy_inspection.md).
- Both use five outer folds, a 0.2 target fraction inside outer training, seed 42 and one sequential CPU process at a time for classification. The document run uses outer and nested StratifiedGroupKFold. LSU reserves class-pure groups in each role and greedily allocates remaining groups. Both protocols verify every retained class in Dfit, Dsearch and Dtest, zero row and group overlap, and each sample tested exactly once. The LSU allocator resolves equal deficits by role order. This concentrates many large genus groups in fold 0 and contributes to unequal fold sizes. Seeded tie balancing is a future protocol decision.
- G=3, L=4, m=128, Tmax=4, Np=50, Imax=5, vmax=0.00001, alpha=1, epsilon=0.05, C0=1, delta_q=0.01, Rq=2, c1=c2=1.4, w=0.9. The document configuration was committed in `aa97a2259e9e6a2d4628d74bfffcc4a3f45fad31` before scoring new folds. The DNA configuration was committed in `9a8f3a6` before the integration fold. Fold 0 ran first, followed by folds 1–4 under the same fingerprint. No settings were selected using these Dtest scores.
- The feature columns are observed on Dfit only. The DNA vocabulary starts from the fixed lexical ACGT 8-mer coordinates and retains only Dfit-observed columns in each fold. Dfit provides JMH, initial weights and fitted candidate parameters. Four adaptive rounds ran in every fold and stopped at Tmax, giving 48 candidate fits per fold. Only the stopping round's three feature sets passed into the next stage.
- Three independently seeded PSO searches started with randomly generated and block-normalized priors and conditional probabilities. Each performed 300 Dsearch fitness evaluations, including the initial swarm. The three historical-best classifiers formed one equal-weight ensemble before its held-out prediction. Fixed class order resolves tied votes. No fitted parameters seeded PSO.
- The November 25 20News fold-0 Dtest had already been examined. The new local library versions regenerated different SGKF partitions from the same records and seed. The original 3,759 holdout records are distributed across new folds 0–4 as 739, 735, 759, 779 and 747. This is a development evaluation on a previously examined corpus. The document control replay matched all 18,828 primary predictions, selected features and split indices.

| Fold | 20News Dfit observed columns | 20News correct / tested | LSU Dfit observed columns | LSU Dfit / Dsearch / Dtest | LSU correct / tested |
|---:|---:|---:|---:|---:|---:|
| 0 | 66,676 | 372 / 3,766 | 60,071 | 4,607 / 1,122 / 3,374 | 57 / 3,374 |
| 1 | 65,843 | 328 / 3,766 | 62,126 | 5,922 / 1,376 / 1,805 | 75 / 1,805 |
| 2 | 65,151 | 349 / 3,765 | 62,471 | 6,258 / 1,427 / 1,418 | 59 / 1,418 |
| 3 | 67,216 | 319 / 3,766 | 62,312 | 6,342 / 1,479 / 1,282 | 68 / 1,282 |
| 4 | 65,435 | 359 / 3,765 | 62,316 | 6,384 / 1,495 / 1,224 | 62 / 1,224 |

## Runtime and diagnostics

Runs used Python 3.12.7, NumPy 2.4.3, SciPy 1.17.1 and scikit-learn 1.9.0. The machine reported Windows 11 Enterprise, Intel Core Ultra 5 225 (10 physical and 10 logical cores), 15.72 GiB visible RAM, about 3.72 GiB free RAM and 547.5 GiB free C: storage at inspection. The installed GPU was a GeForce RTX 5060 Ti with 16,311 MiB VRAM. Numerical libraries were each set to one thread. No GPU was used. Python 3.10 CI pins remain separately defined in `requirements.txt`.

| Measurement | 20News controls replay | RefSeq LSU, two invocations |
|---|---:|---:|
| Feature search, mean per fold | 3.182 s | 4.451 s |
| PSO, mean per fold | 0.744 s | 4.143 s |
| Ensemble construction, mean | 0.000011 s | 0.000022 s |
| Ensemble prediction, mean | 0.014 s | 0.075 s |
| AFS-RGMNB build, mean | 3.926 s | 8.594 s |
| Extra control evaluation, mean | 0.914 s | 4.178 s |
| End-to-end process time | 37.32 s | 76.74 s (17.64 + 59.10 s) |
| Peak process working set | 255.4 MiB | 836.1 MiB |
| Candidate evaluations / PSO searches / fitness calls | 240 / 15 / 4,500 | 240 / 15 / 4,500 |
| Particle resets / coordinate redraws | 986 / 9,458,046 | 3,598 / 80,638,561 |
| Tied votes / held-out records | 15,270 / 18,828 | 8,890 / 9,103 |
| Mean pairwise hard-label disagreement | 92.86% | 99.19% |

Model-building time includes JMH, adaptive subspace selection, swarm initialization and optimization, and ensemble construction. It excludes feature extraction, partitioning, Dtest prediction and controls. End-to-end runtime includes source load, split planning, controls where enabled, and per-fold model/checkpoint writes. It excludes original download, source audits and the final run.json write. The initial 20News run without controls took 33.30 s end to end and averaged 3.90 s per fold for model building. Detailed macro-F1, balanced accuracy, timings and counts are in [experiment_results.csv](experiment_results.csv). Recall, prediction counts and support by held-out class are in [experiment_per_class.csv](experiment_per_class.csv). The proposed ensemble reset 95.95% of LSU particle updates versus 26.29% of 20News updates. These diagnostics are descriptive.

## Reproduction

The [reproduction and server deployment guide](../../docs/experiments/november30_reproduction.md)
lists required private files, public acquisitions, preprocessing commands
and the historical Python environment.

The runs pin the preserved document SHA-256 `2f18b7b11c294dda1d716988f38a4c1184c0344c1eec73ad0f510d0a887b1528` and DNA FASTA SHA-256 `eb0ebac765daf27416b051b7600338a14768c62d94005a12c6975671f0c458a3`. The configurations pin the aligned DNA metadata and population files. Config file SHA-256 values were `ec63faa8ce56f71ee6da3fbca87bc77743e8905815401766e5a9408dad26bab6` (20News) and `73227d8a7df033598eb92a41019563c5535e6ba7b9528ee928caf063e6177319` (LSU). Check out identical config bytes when comparing these file hashes. Each run records source module hashes, partitions, stage seeds, final selected physical feature IDs, particle histories and test predictions under ignored `outputs/2026-11-30/`. The sparse group allocator was refactored to lower memory after these runs. All five frozen LSU split audits, including role-index and group digests, were reproduced exactly after the refactor.

The parsed JSON fingerprints, independent of checkout line endings, are `b263917124ac4d8df76e2797ecd8fb0d1bb3a1fa3828c24f0556dd51a7bc12c4` (20News) and `e6d6973c3a7d10f526ee0a5ed0e2a2ded8333f13ac0abb0a9e28bd53fc7bf2df` (LSU). The current runner records both byte and canonical JSON hashes.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$doc = 'configs/experiments/20news_20261130_v1.json'
$dna = 'configs/experiments/ncbi_lsu_family_20261130_v1.json'
$source = (Get-Content -Encoding utf8 -Raw $doc | ConvertFrom-Json).source_path
python scripts/run_revised_cv.py --dataset-path $source --config $doc --controls --output outputs/2026-11-30/replay-doc
python scripts/run_revised_cv.py --config $dna --folds 0 --output outputs/2026-11-30/replay-lsu0
python scripts/run_revised_cv.py --config $dna --folds 1 2 3 4 --output outputs/2026-11-30/replay-lsu-rest
```

Run directories `lsu-fold0` and `lsu-fold1to4` each report a partial invocation. The five-fold diagnostics in the CSV combine them only after matching their source/config fingerprints and verifying exactly one result per zero-based fold. Each completed fold has its own `metrics.json`, `fold.npz` and `ensemble.npz`. The historical controls and archived outputs remain available. The primary Chi-square + Bagging-MNB comparator still requires the Q08 specification review.
