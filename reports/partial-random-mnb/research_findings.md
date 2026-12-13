# Partial Random MNB · paired development findings

**Partial PSO exceeded Total PSO in all 12 cases. Almost all of that difference was already present before the first velocity update.** The fully Dfit-fitted subset ensemble and the diagnostic prior-only search each beat Partial PSO in all 12 cases. Continue investigating the source of improvement before scaling.

Both smoke comparisons (unit 101, root 42) passed. All 24 variant runs finished, with **zero pending, failed or skipped**. The 687.52 s cumulative ledger includes attempts deferred at live memory checks. Both document smoke jobs resumed. No grid, outer-test evaluation, shared server or Phase C extension was run. The 12 Total replays matched the pinned Phase A role and ordered feature hashes, initial populations, PSO counters, origins, best fitness, ensemble accuracy and tie counts. Their missing per-class and timing diagnostics are now available.

## RQ1 · classification on Dvalidation

Each cell gives the unweighted percentage mean ± population SD in points over six cases per dataset. Repeated deterministic controls count each unit three times, so they reflect only two distinct fits per dataset. Neither the roots nor overlapping units support independent-sample inference.

| Classification method | 20News | Provisional LSU Family |
|---|---:|---:|
| Full fitted MNB, Dfit | **85.36 ± 0.71** | 66.84 ± 0.24 |
| Fitted subset vote, Dfit | 43.20 ± 2.76 | **69.59 ± 0.71** |
| Total, best initial | 8.08 ± 0.57 | 2.70 ± 1.91 |
| Total, independent | 9.15 ± 0.53 | 4.62 ± 1.16 |
| Total, PSO | 8.03 ± 0.65 | 4.11 ± 2.53 |
| Partial, best initial | 40.06 ± 3.47 | 61.56 ± 1.04 |
| Partial, independent | 39.93 ± 3.23 | 61.97 ± 1.14 |
| Partial, PSO | 40.06 ± 3.47 | 61.53 ± 1.08 |
| Diagnostic fitted subset vote, Dsearch | 41.81 ± 2.26 | 57.92 ± 1.28 |
| Diagnostic prior-only random search, Dsearch rows | 42.67 ± 2.81 | 62.52 ± 0.64 |

| Paired change in validation accuracy, percentage points | 20News mean ± SD | LSU mean ± SD |
|---|---:|---:|
| Partial PSO − Total PSO | +32.03 ± 3.34 | +57.42 ± 2.35 |
| Partial initial − Total initial | +31.98 ± 3.40 | +58.86 ± 1.81 |
| Partial PSO − Partial initial | 0.00 ± 0.00 | −0.03 ± 0.46 |
| Partial PSO − Partial independent | +0.13 ± 0.58 | −0.44 ± 0.98 |
| Partial PSO − Dfit subset vote | −3.15 ± 1.55 | −8.06 ± 0.73 |
| Partial PSO − prior-only | −2.61 ± 1.28 | −1.00 ± 0.90 |

| Dataset / PSO | Dsearch vote accuracy | Validation macro-F1 | Balanced accuracy | Tied votes |
|---|---:|---:|---:|---:|
| 20News Total | 8.51% | 5.82% | 7.67% | 82.19% |
| 20News Partial | 44.18% | 38.15% | 38.98% | 33.29% |
| LSU Total | 3.78% | 0.51% | 0.96% | 94.09% |
| LSU Partial | 75.65% | 26.74% | 29.92% | 7.40% |

The LSU Partial accuracy of 61.53% coexists with only 29.92% average class recall. The Dfit subset vote reaches 40.21% average recall. Examine [recall per class](per_class_recall.csv) before drawing conclusions about the families. In 20News, Partial PSO averaged 36.93% on unit 101 and 43.18% on 102. This partition difference dwarfs the paired PSO versus independent gap.

## RQ2 · boundary and resource measurements

Each row summarizes 18 swarms, 4,500 moves and 5,400 fitness evaluations. Every swarm reached 300 calls. The independent arm reused 50 scored particles and added 250, hence 550 distinct PSO-plus-independent evaluations per swarm. Best initial adds none. The prior-only diagnostic separately used 300 draws per subset.

| Dataset / variant | Coordinates | Resets | Velocity coordinates redrawn | Winner initial / reset / accepted |
|---|---:|---:|---:|---:|
| 20News Total | 2,580 | 1,165 (25.89%) | 11,363,223 / 11,610,000 (97.87%) | 11 / 4 / 3 |
| 20News Partial | 276 | 100 (2.22%) | 1,211,162 / 1,242,000 (97.52%) | 16 / 0 / 2 |
| LSU Total | 21,801 | 4,367 (97.04%) | 96,874,685 / 98,104,500 (98.75%) | 3 / 15 / 0 |
| LSU Partial | 425 | 235 (5.22%) | 1,864,053 / 1,912,500 (97.47%) | 14 / 3 / 1 |

The exact layout reductions are 89.30% and 98.05%. Reset rates fell 23.67 and 91.82 points. Absolute redraw counts fell sharply because many fewer coordinates were attempted. Redraw rates fell only 0.36 and 1.28 points. An accepted position may already contain many redrawn speed coordinates.

### Cost for uninterrupted pairs

Seconds per three-member build except peak MiB. Omit both sides of the resumed 20News smoke pair here. Include it in all classification and boundary summaries. Inclusive PSO includes preparation, cache, initialization, all fitness calls, updates and decoding. The timing components overlap.

| Dataset / variant | Pairs | Feature | Fixed estimate | Cache setup | Initialization | Updates | Inclusive PSO | Build | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20News Total | 5 | 5.036 | 0 | 0 | .108 | .589 | .798 | 5.834 | 201.34 |
| 20News Partial | 5 | 5.555 | .020 | .002 | .016 | .485 | .624 | 6.179 | 201.28 |
| LSU Total | 6 | 8.832 | 0 | 0 | .216 | 4.946 | 5.890 | 14.723 | 383.70 |
| LSU Partial | 6 | 8.390 | .012 | .011 | .017 | 2.047 | 2.570 | 10.961 | 383.55 |

Partial minus Total build time averaged +0.345 ± 0.340 s for documents and −3.762 ± 1.439 s for LSU. Inclusive PSO fell by 0.173 and 3.320 s, respectively. Unchanged feature code took different times across isolated runs. Host activity and fixed execution order limit timing interpretation. Mean peak differences (−0.06 and −0.15 MiB) are negligible relative to run variation. One live cache occupies 434,736 or 1,579,152 bytes. No reliable whole-process memory advantage was demonstrated.

## RQ3 · directional optimization

| Dataset / variant | Strict pbest improvements by accepted moves | Strict global improvements by accepted moves | Swarms where accepted beat all initial and reset draws |
|---|---:|---:|---:|
| 20News Total | 214 | 5 | 3/18 |
| 20News Partial | 94 | 2 | 2/18 |
| LSU Total | 2 | 0 | 0/18 |
| LSU Partial | 200 | 1 | 1/18 |

Mean Partial member fitness rose from 39.5606% to 39.5642% and from 73.5994% to 73.6652% on Dsearch. An individual historical improvement need not improve the ensemble vote. All six document validation accuracies tied their Partial initial controls. On LSU one improved, three tied and two fell. Against independent Partial search PSO won 4/6 document and 1/6 LSU cases. Against independent Total search, Total PSO averaged −1.12 and −0.51 points. There is no consistent directional advantage here.

## RQ4 · where did the gain arise?

Partial independent search exceeded Total independent search by 30.78 and 57.35 points. With every conditional row fitted on Dsearch, changing from empirical to independently searched priors raised accuracy by 0.86 and 4.60 points. Replacing only two fitted rows with random rows did not outperform this prior-only diagnostic under the PSO comparison. These patterns support fitted conditional information as a leading explanation. They cannot assign a causal fraction to it because the representation, initialization, class policy and score landscape change together. Dsearch supports both estimation and selection. Its accuracy is optimistic as a development indicator, especially on LSU.

## Audit trail

[Protocol](experimental_protocol.md) · [Case status](case_status.csv) · [All methods](experiment_results.csv) · [Means and variation](method_summary.csv) · [Case differences](paired_method_comparison.csv) · [Wins and dispersion](paired_summary.csv) · [Swarm diagnostics](pso_diagnostics.csv) · [Resource measurements](runtime_memory_comparison.csv) · [Cost differences](paired_costs.csv) · [Limits](limitations_and_next_steps.md)
