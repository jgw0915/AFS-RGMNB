# Corrected-code reproduction of the November 30 experiments

Both datasets completed five outer folds using main at `a860eb6714d10db107e8b000eda5807d882b4cd8` with a clean tracked worktree. Main was fast-forwarded from `e9a10817ef979858e67a11c48d90c3b370297eb8`, and every local and remote development branch present at consolidation was an ancestor of the corrected revision. The original audit and correction commits remain in the history. [Original experiment validation](../2026-11-30/experiment_validation.md) · [Mathematical correction validation](../mathematical-audit/correction_validation.md)

## Inputs, environment and protocol

| Input | SHA-256 |
|---|---|
| Preserved 20Newsgroups counts | `2f18b7b11c294dda1d716988f38a4c1184c0344c1eec73ad0f510d0a887b1528` |
| LSU FASTA | `eb0ebac765daf27416b051b7600338a14768c62d94005a12c6975671f0c458a3` |
| LSU taxonomy TSV | `fd9c10ccf77035bb5303c955d488285b332fd5f86e71d10518d5b5bfd8e1199d` |
| LSU population list | `e4d0f92aa80ef716a50e507bcaa3507f9f7e9c21cf163ae235461dc727d33e7e` |
| Document configuration, replay file bytes | `9fc17bfb7325c8805dd7410ac295b4ddaf0aa11ce2ecc310244f190cebc4f851` |
| Document configuration, canonical JSON | `b263917124ac4d8df76e2797ecd8fb0d1bb3a1fa3828c24f0556dd51a7bc12c4` |
| LSU configuration, replay file bytes | `73227d8a7df033598eb92a41019563c5535e6ba7b9528ee928caf063e6177319` |
| LSU configuration, canonical JSON | `e6d6973c3a7d10f526ee0a5ed0e2a2ded8333f13ac0abb0a9e28bd53fc7bf2df` |

The 20Newsgroups configuration's recorded historical byte digest is `ec63faa8ce56f71ee6da3fbca87bc77743e8905815401766e5a9408dad26bab6`. The exact historical byte representation was unavailable. The tracked file is byte-identical in Git from its freeze commit through the corrected baseline. The replay matched the previously documented canonical digest, the saved adaptive and PSO settings, and the complete split audits. The LSU raw digest matched directly. Both experiments reused the frozen input files. 20Newsgroups has 18,828 rows, 20 topics and 83,415 observed of 83,635 declared source features. The provisional LSU cohort has 9,103 rows, 169 families and 64,066 observed of 65,536 possible overlapping 8-mer columns.

The replay reused the matching installed desktop interpreter at `C:/Program Files/Python312/python.exe`. The local pinned virtual environment serves CI-dependency checks and has different numerical versions. The replay used 64-bit Python 3.12.7, NumPy 2.4.3, SciPy 1.17.1, scikit-learn 1.9.0 and NLTK 3.9.2 on Windows 11 Enterprise (build 26200). The CPU was an Intel Core Ultra 5 225 with 10 physical and 10 logical cores. The OS reported 15.72 GiB visible RAM and 4.51 GiB free before the runs. The installed package resolved to the checked-out `src/afs_rgmnb`. Both runs used the sequential CPU runner and one thread per numerical library.

The shared settings were K=5, G=3, L=4, m=128, α=1, ε=.05, C₀=1, δq=.01, Rq=2, Tmax=4, Np=50, Imax=5, w=.9, c₁=c₂=1.4, vmax=10⁻⁵, root seed 42 and target search fraction .2. The control for best initial particle used the PSO swarm's actual initial population and Dsearch scores. The equal-budget random control started from the same initial population, then evaluated 250 independent positions per group on the same Dsearch rows and subspace, matching the 300 total fitness calls per group.

Before training, input verification and split regeneration matched all ten saved fold audits, including the complete identity-group and sample-order digests, all row arrays, role coverage and zero group overlap. 20Newsgroups had 18,777 groups and LSU had 2,094. Every row appeared in Dtest once. Class order, Dfit column mappings and feature IDs, and adaptive and PSO stage seeds matched. The new checkpoints were checked again against the old ones after the runs.

## Execution

From the implementation repository, use the recorded revision, an empty output destination and the frozen inputs. The data locations and transfer requirements are in the [original reproduction guide](../../docs/experiments/november30_reproduction.md).

```powershell
$py = 'C:/Program Files/Python312/python.exe'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$doc = 'configs/experiments/20news_20261130_v1.json'
$dna = 'configs/experiments/ncbi_lsu_family_20261130_v1.json'
$newsFile = (Get-Content -Raw -Encoding utf8 $doc | ConvertFrom-Json).source_path
$out = 'outputs/reproduction-20261130-corrected-a860eb6'
& $py scripts/run_revised_cv.py --dataset-path $newsFile --config $doc --all-folds --controls --output "$out/20news"
& $py scripts/run_revised_cv.py --config $dna --all-folds --controls --output "$out/lsu"
```

The two runner invocations were sequential. The LSU invocation combined all five folds. Historical LSU end-to-end time is the sum of its two invocations and historical peak memory is their maximum. Each directory holds `run.json` with whole-run measurements and per-fold checkpoints under `fold_00` through `fold_04`. Keep these artifacts and the inputs in the ignored locations.

## Historical versus corrected results

The interrupted session completed all ten folds. The resumed session validated the checkpoints and generated the reports without training additional folds. Each of the six methods had exactly equal saved test metric records in all five folds per dataset. The comparison uses the full-precision historical CSV and verifies it against the original checkpoints. See [fold-level corrected measurements](experiment_results.csv) and [historical versus corrected values](historical_vs_corrected.csv).

| Measurement | 20Newsgroups historical → corrected | LSU historical → corrected |
|---|---:|---:|
| AFS-RGMNB mean accuracy and population SD | 9.172533% ± 0.518773 pp → same | 4.074975% ± 1.280367 pp → same |
| Pooled accuracy | 1,727/18,828 (9.172509%) → same | 321/9,103 (3.526310%) → same |
| Mean feature-subspace construction, s/fold | 3.182264 → 3.148280 | 4.451034 → 4.928041 |
| Mean random generation and PSO, s/fold | 0.743827 → 0.806895 | 4.143069 → 3.889735 |
| Mean ensemble construction, s/fold | 0.00001118 → 0.00001614 | 0.00002162 → 0.00001988 |
| Mean total model build, s/fold | 3.926103 → 3.955191 | 8.594125 → 8.817796 |
| Mean ensemble prediction, s/fold | 0.014321 → 0.012098 | 0.074734 → 0.071183 |
| Mean combined control evaluation, s/fold | 0.914441 → 0.945365 | 4.177620 → 3.920748 |
| End-to-end process time, s | 37.320260 → 37.191707 | 76.736388 → 70.579785 |
| Peak process working set, MiB | 255.43 → 255.63 | 836.08 → 834.77 |
| Whole-particle resets | 986/3,750 (26.29%) → same | 3,598/3,750 (95.95%) → same |
| Coordinate redraws | 9,458,046/9,675,000 (97.76%) → same | 80,638,561/81,753,750 (98.64%) → same |
| PSO fitness calls | 4,500 → same | 4,500 → same |
| Tied votes | 15,270 → same | 8,890 → same |
| Mean pairwise prediction disagreement | 92.86% → same | 99.19% → same |

Model-building time covers JMH, feature-subspace construction, random parameter generation and PSO, and ensemble construction. End-to-end time includes source loading, partitioning, controls and fold checkpoint writes through final result assembly. Control timings are for the whole block. Blank timing cells on control rows indicate individual timings were unavailable. Variability between measurements and the different LSU invocation layouts limit runtime attribution. The CSV accuracy and standard-deviation fields are fractions, except the explicitly labeled Chinese percentage fields. Aggregate accuracy, macro-F1 and balanced accuracy use unweighted fold means. Pooled accuracy divides total correct by total tested. Aggregate timing columns ending in `_s` are means per fold. Reset and redraw denominators exclude initialization.

### First recorded difference and exact agreements

Initial JMH sampling weights differed in every fold. The largest absolute per-coordinate and L1 differences were respectively 7.2703×10⁻¹⁵ and 2.4086×10⁻¹² for 20Newsgroups, and 3.1898×10⁻¹⁶ and 7.2944×10⁻¹³ for LSU. The raw per-feature JMH score vectors were unavailable in historical checkpoints. The maximum adaptive L1-change difference was 4.037×10⁻¹³ and 4.419×10⁻¹⁴, respectively. Later sampling-weight digests, candidate search scores, winners and convergence counters matched exactly. All folds stopped after four rounds at Tmax, with 48 candidate evaluations and three final subspaces.

The original checkpoints saved winners and scores. All ordered candidate draws, including nonwinners, were reconstructed from archived weights, round winners, and seed. Each reconstructed round matched its recorded weight digest and winner. Across 240 draws per dataset, every pair matched. PSO seeds and every logged initial and subsequent fitness history, best-particle index, termination reason and repair count matched. Intermediate particle arrays were unavailable as saved artifacts. A seeded reconstruction of the corrected boundary operations from recorded fitness histories independently matched all 30 corrected winning particles. The archived and newly trained final priors and conditionals were elementwise equal in all 30 members. All 27,931 proposed-method held-out predictions matched row for row. For the five controls, only the saved metric records were available for direct comparison.

## Evaluation limits and validation

These are corrected-code reruns of previously examined development data. The LSU families are provisional and the grouped test folds remain unequal (1,224–3,374 rows). The earlier document holdout was inspected. The correction preserves the observed PSO reset and tie behavior. Independent random search remains ahead on document accuracy, while PSO leads on LSU under these frozen settings. The all-zero JMH policy, valid-position boundary interpretation, reset suitability, velocity bounds and equal-budget PSO comparison remain open. Group independence and the primary Chi-square + Bagging-MNB comparator also require review before formal comparison.

The matching desktop environment passed 132 regression tests with zero failures or expected failures. The checker matched all 13 thesis fingerprints at `059f00b643fd4e94ad0c8eb49b05ac2d9dd6be44`. [Corrected baseline CI](https://github.com/jgw0915/AFS-RGMNB/actions/runs/46403612467)
