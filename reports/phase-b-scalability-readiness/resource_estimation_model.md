# Resource model and desktop measurements

## Working set

Let P=8NpM(1+m) bytes per dense population and S=8M(1+m) per random MNB probability vector. Full retained diagnostics consume about 4GP bytes in population arrays alone. In the compact path, live arrays are bounded by the active swarm. After it leaves scope, retained models scale as O(GS). Velocity blocks cap arithmetic temporaries near the size of 16 particles. At transitions, current and next populations plus personal-best copies, masks and intermediate buffers still matter. Input parsing, sparse copying, JMH's dense working arrays and the evaluation score matrix affect peak RSS.

The scheduler admits an estimated 384 MiB base, 5 times a dataset-specific input allowance (90 MiB documents, 180 MiB LSU), 10P, 32M n_search, 4GS (8GS with controls), 64S and 160TG L bytes for feature history. It multiplies this total by requested concurrent units and reserves 512 MiB of available host RAM. This is a conservative estimate for the two pinned datasets and tested execution path. Reported process peaks include dataset loading. The guard checks free storage and memory at admission and between work units. One in-flight stage may exceed a timed deadline. Actual use on different hosts depends on allocator behavior and system load.

| Training engineering workload | Retained reference RSS after swarms | Compact prepared RSS after swarms | Reference / prepared peak | Reference / prepared swarm time |
|---|---:|---:|---:|---:|
| 20News, G=3, Np=50, m=128, Imax=5 | 173.50 MiB | 156.93 MiB | 201.66 / 200.93 MiB | 0.731 / 0.326 s |
| LSU, same settings | 296.10 MiB | 196.52 MiB | 813.24 / 812.72 MiB | 3.625 / 2.680 s |
| 20News, G=10, Np=50, m=128, Imax=2 | 199.82 MiB | 156.46 MiB | 201.79 / 201.93 MiB | 0.872 / 0.556 s |
| LSU, same ten-swarm workload | 525.32 MiB | 194.52 MiB | 813.65 / 813.88 MiB | 4.114 / 3.485 s |

At G=10, raw retained population bytes fell from 41.28 MB and 348.82 MB to zero. Compact reference scoring preserved the same reduction (156.34 and 193.63 MiB observed retained RSS) with swarm times of 0.872 and 3.957 s. This helps distinguish retention from the prepared scorer's runtime benefit. Total baseline time improved from 4.65 to 4.31 s on 20News and 11.90 to 10.93 s on LSU. Whole-process peaks changed little because input preparation set the high-water mark. [Memory measurements](memory_optimization_results.csv)

## Runtime estimate

At fixed m=128, one update and a single swarm, observed times at Np=50/100/200/400/800 were 0.043/0.073/0.146/0.286/0.577 s on 20News and 0.225/0.467/0.902/1.883/3.486 s on LSU. Use roughly 0.00036/0.0022 seconds per fitness evaluation at that shape as a first engineering estimate that includes update overhead. At m=1,024 and Np=50, a single one-update swarm took 0.125/1.114 s. These coefficients depend on m, search sparsity, updates, M and reset rate. For planning, add a measured load and split allowance, JMH once, G×L×actual feature rounds times the measured per-candidate sampling/fit/score cost, and G×Np×(1+actual PSO updates) times the chosen workload coefficient. Add matched-control time separately. At four versus eight feature rounds the measured prepared feature stage grew from 2.42 to 5.08 s on 20News and 4.15 to 7.47 s on LSU. Re-profile for any proposed configuration outside the measured rungs.

The G=3/10/50/100 isolated group ladder completed with Np=5 and one PSO update on both datasets. The document one-update stress at G=100, Np=800 and m=1,024 took about 193 s end to end and peaked near 802 MiB, with synthetic feature selections from fit-observed columns and no adaptive search. The LSU counterpart was refused at admission. It is unsafe to extrapolate the document run to the full feature and PSO iteration limits. At the maximum LSU settings P alone is 1.03 GiB, so 4GP would exceed 413 GiB before loading or scoring. Compact admission still exceeds the tested desktop allowance at that corner. [Engineering ladder](runtime_benchmarks.csv)

| Worker count | 20News elapsed for four jobs | LSU elapsed for four jobs |
|---:|---:|---:|
| 1 | 12.50 s | 25.40 s |
| 2 | 6.16 s | 13.05 s |
| 4 | 3.15 s | Admission refused at 5,917 MiB requested |

The worker probe starts four independent, matched small jobs (Np=100, G=1, Imax=2, m=128) and includes interpreter startup and private input loading. Per-process peak was about 202 MiB on 20News and 813 MiB on LSU. The summed peaks of concurrent children are an upper bound, since load peaks may occur at different times. Metrics and workload counts matched across successful worker runs. A separate two-worker test executed distinct 20News training units through the scheduler's Windows process pool. Sequential remains the default.
