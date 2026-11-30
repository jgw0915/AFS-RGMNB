# Phase 0 mathematical correctness audit

**Defer large-scale experiments.** The implementation follows the active Chapter 3 sequence on the verified examples and frozen runs. Independent calculations reproduced all 30 final models and all 27,931 archived predictions. Four counterexamples remain, including two numerical failures in the initial feature score. The largest obstacle to scaling the frozen configuration is methodological. In the LSU experiment 13 of 15 winning models came from whole-particle resets and two from initialization. No winning LSU model came from an accepted PSO move.

## Scope and authority

The audit used implementation `6ea18702e40e97ecb8de1edb1379f7a902f195fe` and the clean manuscript at `059f00b643fd4e94ad0c8eb49b05ac2d9dd6be44`. The active include graph ends with the third chapter. Its notation table, compiled Figure 3.1, editable figure edges, prose, 20 displayed equations and supporting Chapter 2 definitions were examined. The first derivation in the numerical report was written from those materials before opening the corresponding production methods and tests in this audit. Local historical notes supplied provenance for underspecified policies. The four new counterexamples are synthetic diagnostics. No research configuration was selected or altered during the audit.

- Tang, Kay and He, Algorithm 3, group a feature against the remaining features and each class against the other classes, summing directed KL terms. Transforming that score into a sampling probability with ε is the thesis's additional rule. [Tang et al.](https://arxiv.org/pdf/1602.02850)
- McCallum and Nigam's multinomial event model justifies using token occurrences, document-level priors and class-independent cancellation of the multinomial coefficient in a class comparison. The Chapter 3 fitted candidate estimates its conditional law on its own selected columns. [McCallum and Nigam](https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-007.pdf)
- Tian and Feng's iterative RaSE uses the fraction of selected sets containing a variable and a strict threshold. Their restricted multinomial sampler and variable set sizes differ from Chapter 3's fixed-m sequential sampler. For weights (1,2,3), m=2, conditioning i.i.d. draws on distinctness gives pair {0,1} probability 2/11. Chapter 3 gives 3/20. Their formal screening guarantees cannot simply be transferred. [RaSE §2.4](https://jmlr.org/papers/volume22/20-600/20-600.pdf) and [variable screening §2.2](https://yangfengstat.github.io/assets/pdf/tian2021rasescreening.pdf)
- Ho's original 2024 thesis, equation 2.11 and Table 5.2, was read from the local PDF (SHA-256 `5779692ceb97bd7ac79aa70ae1508ffdb170bcac3e8840d63ad4331ea921b430`). It provides the inertia example w=.9 in the Naive Bayes table and precedent for boundary reinitialization. Its binary model and velocity limits do not establish the multiclass MNB repair probabilities here. Huang's institutional record supports the random-model motivation. The independent open-uniform block law comes directly from active equation 3.15. [Ho, NCKU](https://nckur.lib.ncku.edu.tw/handle/987654321/315615) and [Huang, NCKU](https://thesis.lib.ncku.edu.tw/thesis/detail/c53cceb0f8360e778c8815798e82fc96/)

## Findings that change the decision

Paths in this section are relative to `src/afs_rgmnb/`. “Verified correct” means agreement for the stated operation and tested domain. The matrix documents individual equations, including working components.

| Classification | Thesis and implementation | Expected behavior | Actual observation and scope |
|---|---|---|---|
| Confirmed implementation defect · numerical stability | (3.2), `methods/feature_scoring.py:68` | Strictly positive α and nonempty other classes give a positive complement even when the other classes have zero counts for j | With α=10⁻¹⁸ and four small count rows, the true complement is about 3.75×10⁻¹⁹, a representable float64. Subtraction yields zero and raises. Reference JMH is (14.00856833,.10727675,.10727675) |
| Confirmed implementation defect · numerical stability | (3.3–3.4), `methods/feature_scoring.py:71` | Near-equal token laws give a small KL of second order in their differences. Its ratios still determine q | With α=1 and three rows at 10⁹ counts per coordinate plus diagonal increments 1,2,3, true scores are (0.875,1.625,2.375)×10⁻¹⁸ to displayed precision. Production gives about (56.386,57.136,.8125)×10⁻¹⁸. At ε=.05 this demotes the highest-weight feature from .4795 to .0234. Both positive cancellation error and loss of small contributions matter |
| Confirmed implementation defect · validation | (3.14), `methods/mnb.py:199` | Every entry must lie below one when at least two entries are positive and a block sums to one | `from_parameters` accepts a prior with first entry 1+10⁻¹³ and two 10⁻¹³ entries. The sum tolerance admits an individually impossible value. This is an imported-parameter counterexample |
| Confirmed implementation defect · diagnostic | (3.20), `experiments/test_controls.py:27` | The number of tied maxima is independent of the storage order of class labels | Hard vote on three samples with class order (9,2,15) returns the correct first label. With one vote per class, diagnostic `searchsorted` reports zero tied samples, expected three. Archived runs used sorted labels and independently reproduce both historical tie counts |
| Verified correct | (3.6–3.13), `methods/random_subspace.py:11,100`, `methods/adaptive_search.py:53` | Sequential weighted draws, subspace-specific MNB, search-set group winners, updated q, consecutive stopping and final-round retention | All six draw paths match exact probabilities. A separate seven-round count example reproduces every candidate score, winner, L1 change, streak and final subset |
| Verified correct | (3.15–3.19), `methods/random_generation.py:75`, `methods/pso.py:123,189` | Fresh normalized uniforms, scalar coefficients, synchronous moves, coordinate repairs, preserved personal/global histories and exact fitness-call budget | Small independent scalar swarm matches the full fitness history, final positions and velocities. Frozen replay matches every saved winning parameter and the repair counts for every generation. This verifies the declared repair convention |
| Ambiguous specification | (3.4), `methods/adaptive_sampling.py:30` | At a zero score sum the active equation gives 0/0 | Implementation rejects. A historical note suggests uniform fallback, and equal positive scores already yield a uniform distribution. Neither the old fallback nor the rejection follows uniquely from (3.4) |
| Ambiguous specification | (3.8–3.9,3.16–3.19), `methods/mnb.py:262`, `random_subspace.py:100`, `pso.py:132,184,238` | Argmax may have multiple elements. The chapter specifies a fixed representation, synchronous bests, particle reset and position equality | Code fixes first maximizing candidate/class/particle, uses addition, independently uniform coordinate redraws, strict raw (0,1), post-repair block division and retained repaired speed. An exact singleton stops at initialization. The binary antecedent and historical clarification support parts of this map. The active text does not fully prescribe its endpoint, tie and initialization details. The saved first-index maximizer can switch even at equal global score |
| Methodological limitation · search and voting | (3.15–3.20), `methods/pso.py:150`, `methods/ensemble.py:23` | A whole-particle reset is the union of coordinate violations. A three-member multiclass ensemble may produce three different labels | 26.29% and 95.95% whole resets, with 81.10% and 97.66% of final ballots tied in 20News and LSU respectively. Both frozen controls and the new simulation support a sensitivity analysis before extrapolation |
| Further verification required · evaluation protocol | §§3.2.2,3.5, `data/splitting.py:214,417`, `experiments/runner.py:94` | Similar-size, stratified outer folds, disjoint data roles, independent evaluation | On fixed splits, Dfit alone sets the feature axis and candidate parameters. Dsearch ranks those candidates and PSO positions. The held-out inputs are mapped before training but enter prediction only after H. Labels and identity information used in split design are distinct from model fitting. LSU's coverage rule results in unequal fold sizes and its biological independence remains provisional. 20News includes a previously examined holdout |

The numerical JMH failures have **not** been established as causes of the November 30 accuracy. The nine-column panels checked per archived fold reproduce the relative weights at the stated precision. The frozen votes, historical-best positions and headline measurements remain valid evidence for those executions. [Independent numerical results](independent_numerical_verification.md) and [frozen experimental limitations](../2026-11-30/experiment_validation.md).

## What the original tests established

Several original tests already contain independent checks. The multiclass JMH test explicitly forms the mixture from other classes, the subspace MNB tests include a hand calculation and an sklearn comparison, and the PSO velocity test evaluates two scalar-weighted updates by hand. The holdout mutation test compares serialized models across two fixed-partition evaluations. These checks would detect several plausible equation or leakage errors.

Other assertions establish narrower facts. The stage-order spy uses production `update_probabilities` to construct an expected vector. The PSO stage mocks fitness for selected transitions. A seeded repeat or serializer round trip can reproduce the same error twice. The old zero-score test verifies a declared rejection convention, not a unique consequence of the manuscript. The old vote test uses a non-sorted class order for prediction but does not run the supplemental tie reporter on that order. Ordinary absolute tolerances in near-zero KL comparisons can also hide a large change in normalized weights.

The ten added tests include exact enumeration, a rational-count/70-digit KL oracle, a seven-round comparison and a scalar swarm using ordinary probability products. Four tests encode desired behavior with `unittest.expectedFailure` so their failures remain visible until corrected. [Original and new test mapping](equation_code_test_mapping.md).

## Reproduce this audit

Run from the implementation repository root with the package installed. The simulations and synthetic regressions require no research datasets. The archive replays require the private frozen inputs or output paths described in the November 30 reproduction guide. Commands read the old records without training on either dataset.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
python -m unittest discover -s tests -p test_independent_math_audit.py -v
python tools/audit_pso_boundaries.py
python tools/audit_pso_boundaries.py --archive outputs/2026-11-30
python tools/audit_swarm_history.py outputs/2026-11-30
python tools/audit_saved_folds.py
python -m unittest discover -s tests -v
python tools/check_thesis_spec.py
git diff --check
```

The original suite passed 122/122 before the audit. The final suite ran **132 tests, with 128 passes and four expected failures**. Both the November 30 desktop environment (Python 3.12.7, NumPy 2.4.3, SciPy 1.17.1) and the local environment with the CI-pinned numerical dependencies produced that outcome. All 13 thesis fingerprints matched the clean reviewed revision. Archival reproduction and simulations were performed in the desktop environment. The six reports and their audit tools are local additions. [Reproduction guide for the archived inputs](../../docs/experiments/november30_reproduction.md).

For a decision on resources, start with the [boundary evidence](pso_boundary_analysis.md) and [scalability analysis](scalability_mathematical_risks.md). The [correction and acceptance criteria](recommended_corrections.md) separate numerical repairs from changes requiring scientific approval.
