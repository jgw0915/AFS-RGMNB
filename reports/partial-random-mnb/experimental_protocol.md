# Matched development protocol

Use the Phase A training-side fold-0 allowlist. Verify the frozen config, source, label/group inputs, private container hash and the 12 pinned AB receipts. Decode only fit and search index arrays. Preserve natural counts and grouping. Source populations are 18,828 preserved documents (20 topics, 83,415 observed of 83,635 columns) and 9,103 provisional LSU records (169 families, 64,066 observed of 65,536 possible columns). Fit-only columns differ by partition.

| Dataset | Unit | Dfit / Dsearch / Dvalidation | Fit columns |
|---|---:|---|---:|
| 20News | 101 | 9,034 / 3,019 / 3,009 | 58,071 |
| 20News | 102 | 9,034 / 3,019 / 3,009 | 57,718 |
| LSU | 101 | 3,493 / 1,182 / 1,054 | 57,705 |
| LSU | 102 | 3,493 / 1,182 / 1,054 | 57,779 |

These targets are from the archived [protocol](../pso-effectiveness-phase-a/training_validation_protocol.md). Match all three row digests, class coverage, disjoint groups, vocabulary size and ordered original-column hashes. No Dtest metrics. Within a dataset the two units overlap, and three roots reuse a unit. Six cases describe sensitivity. No independent-replicate inference.

## Prespecified settings and comparisons

Use G=3, L=4, m=128, Tmax=4, α=1, ε=.05, C₀=1, δq=.01, Rq=2, Np=50, Imax=5, w=.9, c₁=c₂=1.4, vmax=.00001. Use reference sampling with feature seed 42. Group seed is the first uint32 of SeedSequence([root, zero-based group]) with roots 42, 43, 44. Each variant starts its own initialization and PSO stream at this seed. Independent extra draws, pair selection and prior-only diagnostics use separate SeedSequence inputs appending 117, 271 and 373 to that group seed respectively. No assumption of identical particles across dimensions.

* RQ1 compares Partial and Total PSO on Dvalidation. RQ2 covers dimensions, resets, redraws, timing and memory.
* RQ3 compares PSO to independent search within each layout. Both start with the same 50 scored particles per swarm, then independent search draws exactly the actual PSO evaluation count minus 50. Both use the same Partial pair and fixed rows. Best initial uses the first maximum. The nominal ensemble budgets are 150 initial and 900 each for PSO and random, costing 1,650 distinct calls together at the cap. Vote scoring is outside these budgets.
* RQ4 uses full and subset Dfit MNB, fitted-subset Dsearch MNB with empirical search priors, and independent normalized-uniform prior search with every row fitted on Dsearch. Prior-only gets the actual Partial PSO per-swarm budget. These diagnostics do not resolve Q08 or constitute a causal decomposition.

Phase A archived accuracy, ties and origin records are reusable. Its aggregate seconds combine control work, and the receipts lack per-class predictions, macro-F1 and separate build and update times. For matched timing and those missing metrics, replay only the specified Total cases, checking initial hashes, group seeds, counters, winner origins, final fitness, ensemble accuracies and ties against Phase A. Replay the feature stage in isolated processes to time both complete builds, requiring identical selections. No tuning, Phase C or server work.

## Execution and recovery

Run from the repository root on the measured Python 3.12 stack with private inputs and Phase A receipts in place.

```powershell
python -m scripts.run_partial_panel smoke
python -m scripts.run_partial_panel panel
python -m tools.report_partial_panel
```

Smoke is unit 101, seed 42 for both datasets and both variants. It counts toward the panel. Run the remaining panel only after checking the smoke receipts. One numerical worker, one thread per numerical library, 1,800 seconds cumulative including child startup, live Phase B admission, 3,072 MiB cap, 512 MiB host reserve, and atomic work under ignored outputs/partial-random-mnb. Repeat the same action for admission deferrals. The time ledger updates on child return, including normal failures. A parent process killed externally can miss an in-flight interval. Account for it manually before restarting. Existing receipts bind exact raw code bytes, package stack, config, source and roles. Preserve that checkout and line endings for resumption.

The LSU path assembles CSR in batches of 128 rows. Admission uses Phase B's 384 MiB base, five input allowances (24 MiB documents, 72 MiB for batched LSU), ten active population equivalents, full retained models, temporary scores, history and fixed cache. The extra fitted control uses 16-class blocks. Charge the larger stage, credit at most the already resident private part of the worker's base once, and preserve the reserve. The estimate is a planning allowance, not an observed peak.

## Reading the tables

Results are fractions. Paired differences are left minus right in percentage points. Means and population SD describe the observed cases. Recall is by original class on Dvalidation. Dsearch ensemble accuracy differs from per-swarm fitness. The accepted-beats-fresh flag requires a strictly higher search accuracy than all initialization and reset candidates within that PSO run. It does not compare with the separate independent-search arm. Winner is the origin of the retained best, even when an equal score changes the winning particle. Reset denominator is attempted particle moves, redraw denominator is attempted velocity coordinates.

Feature seconds sum recorded statistics, JMH, sampling, fitting and scoring kernels. Inclusive PSO seconds include preparation, initialization, fitness, updates and decoding. Build seconds add feature kernels and ensemble construction, excluding extra independent search, loading, metrics and checkpoint I/O. Other timing columns overlap. Peak MiB is child process lifetime working set through compact fitting including input loading and matched independent draws. Final peak includes subsequent fitted controls and scoring. Resumed jobs can combine saved and current timings, with peak limited to the current process. Peak values are not isolated particle allocations.
