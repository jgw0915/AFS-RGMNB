# Engineering requirements before a larger study

**Memory sets a hard limit on the proposed grid.** At 169 classes, m=1,024 and Np=800, one dense float64 population occupies 1.033 GiB. The existing result holds final positions, velocities and personal bests, plus initial positions when diagnostics are enabled. Retaining those four arrays for 100 groups alone would require about 413 GiB. Transient candidate speeds, next positions, the score matrix and inputs need additional capacity. The desktop reported 15.72 GiB visible RAM and 4.84 GiB free at inspection. It has a Core Ultra 5 225 with 10 cores / 10 logical processors and an RTX 5060 Ti. The numerical runs use sparse CPU operations.

**Cost per fold.** If no convergence stop fires, G×Np×(1+Imax) gives 16,080,000 proposed fitness evaluations at the high corner. G×L×Tmax gives up to 80,000 fitted feature-candidate evaluations at L=4. The independent-random control shares initial fitness but requires up to another G×Np×Imax evaluations. Increasing G also changes adaptive sampling and voting, and increasing m changes both MNB scoring and reset exposure. A rectangular sweep cannot attribute effects to any one of these changes.

| Requirement | Acceptance evidence before scaling |
|---|---|
| Stream one swarm at a time | Retain only its historical-best model, vote accumulators, small curves and aggregate counters after scoring controls. Compare the legacy and streaming paths on identical seeds, selected columns, stop conditions and bitwise predictions. |
| Bound temporary allocations | Benchmark actual peak working set while scoring a labelled candidate batch; reserve headroom for sparse input, Dfit statistics, native libraries and OS. Record process lifetime peak separately from incremental allocation. Reject jobs that exceed the measured memory envelope. |
| Preserve the coupled RNG stream | Compare initial positions, scalar coefficients, coordinate redraw counts, whole resets and final historical bests. Batching that consumes random numbers in a new order requires a separate comparison. |
| Make a recoverable search unit | Persist validated source/configuration, software, role and ordered subspace fingerprints. An exact mid-swarm restart also needs generator state, iteration, positions, velocities, personal bests and tie ordering in ignored storage. Verify interrupted versus uninterrupted trajectories. |
| Separate feature work from member search | Cache only when training-role, m, G, adaptive settings and seed agree. Reuse verified historical-best prefixes for longer iteration caps if the exact convergence condition permits. Recompute ensembles at the requested checkpoints. |
| Schedule from measured throughput | Keep BLAS at one thread; profile a single job before permitting independent fold workers. Record wall time, control overhead, peak memory and resource contention. Stop the queue on time or memory exhaustion. |
| Gate the experiment scientifically | Predeclare data roles, paired controls, outcome and decision rule. Review strict movement-origin gains, validation differences, voting ties and the fitted baseline before increasing any budget. |

## Reproduction and recovery

Run from the repository root on the reviewed branch with the original input files and the two corrected fold-00 checkpoints available in ignored storage. Python 3.12.7, NumPy 2.4.3, SciPy 1.17.1, scikit-learn 1.9.0 and psutil 7.2.2 were present. The driver sets OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and MKL_NUM_THREADS to one before importing numerical libraries. psutil provides the available-memory check. Production code and dependency requirements remain at the corrected baseline.

~~~powershell
$py = 'C:/Program Files/Python312/python.exe'
& $py tools/phase_a_boundaries.py
& $py scripts/phase_a_pso.py --budget-minutes 30
& $py scripts/summarize_phase_a.py
~~~

The second command is also the resume command. It checks existing case identities, including code and environment signatures, skips complete cases and writes the next receipt atomically. Each invocation has its own elapsed-time allowance. The deadline is checked between swarms; an in-flight swarm and its control may finish after a deadline. A partial ensemble is restarted. Use one writer per output directory. Only run the first command when recreating the simulation. The summarizer can export completed cases alone; check case counts before treating an export as complete.

Private input and checkpoint locations follow [the frozen protocol](training_validation_protocol.md). Machine-readable case receipts live in `outputs/pso-effectiveness-phase-a/`. Each case's seconds cover its three sequential swarms, fitted and random controls, tracing, predictions and voting; they exclude input loading, partitioning, adaptive subspace construction and checkpoint I/O. Peak bytes are the process-lifetime working-set high-water mark through that case, so shared earlier allocations can determine it. The curves charge shared initialization to each comparator's nominal budget and count additional independent draws separately. Use the tracked CSVs for comparisons. Never interpret combined diagnostic timings as PSO-only production timings.
## Completed resource pilot

All 48 velocity/control cases and 24 budget cases finished in the first 30-minute allocation. The 72 measured case intervals totaled 393.10 seconds. Mean baseline case times were 1.56 s for 20News and 6.87 s for LSU. At 100 particles and five updates they rose to 3.11 s and 13.65 s. At 50 particles and ten updates they were 2.93 s and 12.95 s. Peak process working set was 0.796 GiB. The regression suite ran briefly during the budget pilot; timings describe this desktop workload. Doubling either budget roughly doubled case time.

Every one of the 216 swarms reached its iteration cap. The ten-update runs matched their five-update prefixes on recorded best fitness, evaluations, reset counts and origin-specific personal improvements. All initialization digests matched across paired velocity bounds, as did the matched independent-random curves. Reissuing the resume command after completion skipped all 72 cases. The test suite passed 139/139, including seven diagnostic tests; all 13 thesis fingerprints matched.
