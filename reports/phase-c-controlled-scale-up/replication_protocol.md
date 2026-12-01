# Frozen Phase C protocol

Select the first two feasible saved outer training pools in ascending order starting at fold 1. Phase A used fold 0. The feasibility audit checked rows, coverage and identity groups only. It selected folds 1 and 2 for both datasets, with split seeds 102 and 103. Transfer and load only the saved fit/search row allowlists. Audit every split and derive the vocabulary from Dfit. Dsearch scores candidates and particles. Dvalidation assesses the fixed proposed and control models. The same document or sequence can occur in different outer training pools. These overlapping pools are development evidence.

| Dataset and unit | Dfit / Dsearch / Dvalidation rows | Disjoint groups in same order | Smallest class in each role |
|---|---|---|---|
| 20News 102 | 9,036 / 3,017 / 3,009 | 9,000 / 3,016 / 3,007 | 302 / 101 / 100 |
| 20News 103 | 9,034 / 3,017 / 3,012 | 8,997 / 3,016 / 3,009 | 301 / 101 / 100 |
| LSU 102 | 4,717 / 1,358 / 1,223 | 641 / 527 / 560 | 2 / 1 / 1 |
| LSU 103 | 4,822 / 1,618 / 1,245 | 606 / 462 / 574 | 2 / 1 / 1 |

Both 20News splits retain all 20 labels. Both LSU splits retain all 169 provisional families and use merged exact-count and biological identity groups. The minimum counts limit precision for rare families. Use the class-coverage allocator and 60/20/20 targets established in Phase A. No class filtering or repeat split search for accuracy.

Replication uses three seeds 42, 43 and 44 for each of 50 particles × 5 updates, 100 × 5 and 50 × 10. Each starts with m=128, G=3, L=4, Tmax=4, vmax=1e-5. Feature seed 42 is fixed and the swarm seed is derived from each root seed and ordered member index. The prepared CPU fitness path retains float64 equivalence. Use the reference sequential sampler, compact PSO and one numerical thread. Independent random search shares the complete initial population through its already-scored first maximizing member, then uses the historical independent stream for the number of actual post-initialization evaluations. Include fitted-subspace, best-initial, majority and full fitted MNB references.

Measure the per-unit paired percentage-point difference between PSO and independent random search, summarized by seed and pool and by simple mean. Track final member origin and every strict swarm-best improvement. A mean LSU ten-update advantage that repeats on both pools supports replicating the ensemble outcome. Evidence for directional search additionally requires accepted-movement winners or strict global improvements. Report both.

Run the three additional small pilot settings in both pools with seed 42. Pair the contrasts with the existing seed-42 baseline. Always run the full adaptive routine at G=10. Report ties, pair disagreement, iteration count, convergence deltas and final ordered subspace matches. The combined setting changes three factors, so its effect is joint. No pilot will choose settings for held-out test evaluation.

Reserve a shared 30-minute execution budget for the two datasets and the two schedules. Pass the remaining time between invocations. Checkpoints guard each unit, completed adaptive round and swarm boundary. One already-started round, swarm plus matched control, or final scoring stage may run to its next safe boundary. Keep the 3,072 MiB admission cap and one worker for all scientific cases. The frozen settings and private allowlist hashes are in the schedule and manifest.
