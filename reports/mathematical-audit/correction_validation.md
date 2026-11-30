# Targeted mathematical corrections

The published audit commit is `99235884e331ec9349df722f5815afb7d9dd8839`. This follow-up corrects its four reproducible defects under the same Chapter 3 specification.

| Original defect | Corrected source | Mathematical justification | Independent regression | Before → after | Test result | Remaining limitation |
|---|---|---|---|---|---|---|
| Leave-one-class-out cancellation, Eq. 3.2 | `methods/feature_scoring.py`, `jmh_scores` | Prefix and suffix sums aggregate only nonfocal class events, weighted by sample counts and divided by the nonfocal sample count. Both outcomes are summed directly. Sparse counts and bounded column blocks avoid a full dense class-by-vocabulary matrix | `test_representable_leave_one_out_complement`, four rows, α=10⁻¹⁸, 70-digit reference | A positive complement of about 3.75×10⁻¹⁹ previously rounded to zero in subtraction and raised. Corrected JMH is (14.00856833, .10727675, .10727675), within 1.34×10⁻¹⁵ maximum relative error of the reference | Pass | The probability calculation still has float64 representability limits |
| Bernoulli KL cancellation, Eqs. 3.3–3.4 | `methods/feature_scoring.py`, `_kl_component` | Subtract each outcome's signed probability change from its log term. Those linear terms cancel in the sum. For relative differences up to 1%, approximate (1+u)log(1+u)−u through degree eight, starting with u²/2. This preserves the small positive quadratic term | `test_nearly_equal_token_laws_keep_their_jmh_scale`, including reordered classes, exact rational inputs and 70-digit reference | Incorrect ordering and q=(.48517531,.49140701,.02341767) → scores close to (.875,1.625,2.375)×10⁻¹⁸, max relative error 9.37×10⁻⁸, and q=(.18717949,.33333336,.47948714) | Pass | Differences below float64 resolution may be indistinguishable. Exact equal class probabilities still score zero. The all-zero policy remains open |
| Invalid probabilities accepted inside sum tolerance, Eq. 3.14 | `methods/mnb.py`, `_validated_parameters` | Each block has at least two strictly positive entries summing to one. Therefore each entry must be strictly below one | `test_parameters_above_one_are_rejected`, original prior fixture and conditional rows with endpoints 1 and 1+10⁻¹³ | Invalid prior formerly accepted → rejected. Invalid conditional rows also rejected | Pass | A computed coordinate rounded to one is rejected under the same open-domain check |
| Ties miscounted in unsorted order, Eq. 3.20 | `experiments/test_controls.py`, `_vote_metrics` | Count votes using the ensemble's declared label-to-column mapping | `test_tie_diagnostic_respects_declared_order`, unsorted numeric, sorted numeric and unsorted string labels | Original order (9,2,15) counted 0 ties out of 3 → 3 ties out of 3. Hard predictions still select the first maximizer | Pass | Applies to the supplemental diagnostic. Prediction and tie breaking follow the existing vote rule |

Source paths in the table are relative to `src/afs_rgmnb/`. The original fixtures retain their assertions and tolerances. The four expected-failure decorators were removed.

## Archived model and JMH checks

Using the fingerprinted inputs and ten frozen fold checkpoints, `VotingEnsemble.load` accepted all archived models. Predictions from the reloaded ensembles matched the saved labels record by record. The corrected diagnostic reproduced the saved tie counts.

| Dataset | Reloaded members | Identical predictions | Tie count | Largest absolute q difference | Largest L1 q difference | Largest Decimal panel share difference | First-round draws changed |
|---|---:|---:|---:|---:|---:|---:|---:|
| 20Newsgroups | 15 | 18,828 | 15,270 | 7.28×10⁻¹⁵ | 2.41×10⁻¹² | 1.12×10⁻¹⁶ | 0 / 60 |
| Fungal LSU Family | 15 | 9,103 | 8,890 | 3.20×10⁻¹⁶ | 7.30×10⁻¹³ | 2.23×10⁻¹⁶ | 0 / 60 |

Scores were recalculated only on the frozen Dfit rows and columns. The q differences compare newly calculated initial weights with those stored in `fold.npz`. The panel check reuses `tools/audit_saved_folds.py` and compares the relative initial score shares against 60-digit Decimal calculations at nine representative columns per fold, including weight extremes. The sampling check ran the existing sampler twice per fold using the stored search seed, once with saved q and once with recalculated q. It compared all 12 ordered first-round candidate draws per fold.

This establishes compatibility when reloading archived models and agreement for the tested initial draws. Future draws can change if corrected probabilities move a random draw across a sampling interval. Later rounds and PSO were outside this compatibility check. A full frozen-protocol rerun is required to report corrected-code CV accuracy and runtime as measured results. Use fresh output directories for that rerun. The historical outputs, configurations, and audit's PSO reset evidence remain the reference for the original execution.

## Validation

Both Python 3.12.7 environments passed **132 of 132 tests** with zero failures or expected failures. The desktop numerical stack used NumPy 2.4.3 and SciPy 1.17.1. The local CI-pinned stack used NumPy 1.26.4 and SciPy 1.11.4. The thesis fingerprint checker matched all 13 sources at revision `059f00b643fd4e94ad0c8eb49b05ac2d9dd6be44`. Git whitespace checks passed.

The code is ready for further bounded development. Large-scale experiments still depend on resolving the all-zero JMH policy, the exact valid-position and repair interpretation, whole-particle reset suitability, velocity bounds, whether to propose a different probability-space parameterization, and PSO's advantage over equal-budget independent random search. [Original audit and boundary evidence](pso_boundary_analysis.md)
