# Total Random MNB · verification before revision

The December 11 manuscript SHA-256 is 2964127ba4afec1d34a9d62fac4bc0f303f2cc9d044ef2c678b02d19478e0e72. The local and remote thesis revision is 059f00b643fd4e94ad0c8eb49b05ac2d9dd6be44. The read-only checker matched 13/13 reviewed files, including the PDF. main.tex includes First, Second and Third Chapter and the latter inputs chapter3-notation-table. No Chapter 4 is active. PDF pp. 31–33 and the source specify full generation. No fingerprint changes.

Review used the [equation matrix](../mathematical-audit/equation_code_test_mapping.md), [correction tests](../mathematical-audit/correction_validation.md), [original mapping](../../docs/methodology/chapter3_implementation_mapping.md) and [Phase B replay](../phase-b-scalability-readiness/reference_equivalence_validation.md). No new incompatibility found in the tested domain.

| Equations | Verified behavior and implementation |
|---|---|
| 3.1–3.3 | Dfit-only count and sample denominators, directly accumulated leave-one-class-out mixture and stable two-event KL in feature_scoring. Both cancellation fixes retained. |
| 3.4–3.6 | Score normalization plus exploration, positive unit weights, sequential reference sampling of m distinct columns. Race sampler is optional and changes seeded paths. Zero total score fails explicitly (Q01). |
| 3.7–3.9 | Dfit empirical priors and smoothed within-set rows, sparse log scores, first maximum Dsearch accuracy in each group. |
| 3.10–3.13 | Inclusion frequency, strict threshold, renormalization, inclusive L1 streak or iteration cap. Only last G selections pass to independent searches. Phase B checkpoint hooks preserve order. |
| 3.14–3.16 | Open uniforms with zero rejection. Prior block then M row-major blocks, positive finite unit sums with strict upper-domain correction. M(1+m) bounded velocity coordinates. |
| 3.17–3.19 | Full-class Dsearch accuracy. Strict pbest, first maximizing historical particle (ties can change identity), synchronous generation, fixed .9 inertia and two scalar draws per particle. Redraw invalid speed coordinates. Q07 uses raw z+v strictly inside (0,1), otherwise regenerate position and velocity while retaining histories. Exact position equality including initialization, or update cap. Phase B blocks arithmetic before sequential repairs. |
| 3.20 | Decode one historical winner per group, exactly G equal votes, first class in declared order. Corrected tie counter handles nonsorted labels. |

Phase A added instrumentation. Phase B added prepared scoring and compact retention. No package change from Phase B through consolidation. The Phase C scheduler extends opt-in training pools and receipt fields. Local Python 3.12.7, NumPy 2.4.3, SciPy 1.17.1, scikit-learn 1.9.0 and psutil 7.2.2. Full unittest discovery passed 152 tests, including 10 independently rerun numerical audit fixtures. git diff --check passed.

The [corrected evidence](../2026-11-30-corrected-reproduction/reproduction_validation.md) gives unweighted mean accuracy 9.172533% on 20News and 4.074975% on provisional LSU (pooled 3.526310%). Summing both private Phase B replay receipts yields 10 folds, 480 ordered draws, 30 models and 27,931 predictions. These are prior verified runs. No new outer scoring. Phase A documents frequent resets, limited accepted improvements and dependence on the repair rule. Q07 is an interpretation, Dfit vocabulary is conservative, and Q08, settings and cohort validity remain open.
