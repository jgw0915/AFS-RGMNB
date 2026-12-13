# Frozen development protocol

[Default panel](../../configs/experiments/phase_c_progressive.json) · [enumeration](experimental_schedule.csv) · [input hashes](../../configs/deployment/phase_c_inputs.json) · [CLI](../../docs/deployment/LAB_SERVER_EXECUTION_GUIDE.md)

Both preserved count datasets retain their historical populations. 20News has 18,828 observations, 83,415 observed columns and 20 classes. The provisional LSU Family cohort has 9,103 observations, 64,066 observed overlapping 8-mers and 169 classes. The training packs contain outer training only. Both units use the original training pool and disjoint groups within each 60/20/20 split. Dfit establishes the vocabulary. Dsearch is used for adaptive scoring, conditional estimation and search. Dvalidation supplies one development evaluation per method and can influence subsequent configuration selection. No formal test. Preflight validates file and array digests, exhaustive allocation, class coverage, group isolation, row order, role sizes and Dfit column hashes.

|Dataset|Unit|Dfit vocabulary|
|---|---|---:|
|20News|101 / 102|58,071 / 57,718|
|LSU|101 / 102|57,705 / 57,779|

## Pairing

Screening uses root 42. Full includes 42,43,44. A fixed configuration on both datasets and units has 4 or 12 cases. SeedSequence inputs [root,701,g] drive bootstrap draws, [root,g] generates the first uint32 swarm seed s, and [s,271], [s,117], [s,373] select the pair, extra independent candidates and prior-only draws. Feature seed 42 isolates model randomness. B01 and B02 see Dfit plus Dsearch labels within the common Dfit vocabulary, matching G, and B02 also matches m. Dfit variants end in F. B03 is pooled without bootstrap. BAG is a separately configured Chi-square baseline (512,10 by default), with its own selection budget. Do not describe it as optimally tuned. B04 aliases P01. See [algorithm](mathematical_specification.md).

S0 measures B arms plus P01. All other stages include P02–P05 and those same comparators. S5 adds P06. Full and inertia use matching initial positions, velocities, pair, fixed rows and evaluation counts. Unequal early stopping rejects that case. P03 consumes G·Np shared evaluations, P04 shares starts and adds exactly the P05 updates, and P02 uses a full separate matched budget. The repeated P06 initial evaluations cost CPU but supply no new candidates.

## Order and decisions

Start with S0. S1 varies m with the reference held fixed. S2 varies G (no nesting assumed), S3 L, S4 Tmax with actual stopping retained. S5 tests inertia, S6 Np, S7 independent Imax caps with identical seed definitions. S8 includes the reference, two sizes, population × iterations and a joint interaction. It has four non-reference slots maximum. No Cartesian expansion. Default settings were frozen before measurements. Treat S8 as a design for review, not the result of tuning. Each sequential proposal records its parents and source digest. Select manually using validation gains relative to both Bagging benchmarks, time, search diagnostics and admission headroom. Keep a frozen copy before confirmation. No automatic winner or promotion. Use a fresh training-side validation design after tuning.

## Estimands

For a given dataset, stage, level and arm, average completed case accuracies, with population SD (divide by n). Subtract within the identical case first, P05 minus each arm. Report percentage points, wins/ties/losses by exact accuracy, seconds and the actual counts. One case gives a descriptive SD of zero with no replication information. No independent-sample tests across overlapping units, repeated seeds, swarms or members. Missing cells stay empty. Time excludes resumed cases. Exact shared cache hits reuse the original timing and cannot establish an additional replication.

Union counts distinct selected features. Overlap is mean pairwise Jaccard. Disagreement is mean pairwise fraction of differing validation predictions. The tie rate counts samples with multiple top vote totals. The manifest retains member accuracies, selected search scores, convergence and subgroup traces. Diagnostic ratios use total redraws over coordinates and resets over moves, L2 over accepted moves and cosine sums over defined nonzero norms. Peak RSS and sampled CPU describe engineering behavior only.
