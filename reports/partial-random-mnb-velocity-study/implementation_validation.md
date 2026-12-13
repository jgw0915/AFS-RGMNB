# Validation record

The [prior audit](../partial-random-mnb/independent_audit.md) covered 162 tests at 4e47179 and found no critical or major discrepancy. The original manuscript hash matched 2964127ba4afec1d34a9d62fac4bc0f303f2cc9d044ef2c678b02d19478e0e72 and the source checker returned sources_match=true at Master-Thesis 059f00b643fd4e94ad0c8eb49b05ac2d9dd6be44. The recovery check independently confirmed both. The read-only thesis tree remained clean.

## Numerical checks

* The study passed 166 tests before execution (15.378 s). Fresh final discovery on Python 3.12.7 passed 166 in 15.583 s. The ten [independent fixtures](../../tests/test_independent_math_audit.py) also passed separately in 0.170 s. They are included in the 166. See [commands](reproduction_guide.md).
* [VelocityTests](../../tests/test_velocity.py) at d0683e7 cover invalid intervals, one repair in each direction, retention of legal coordinates, positive velocity with a decreasing probability, reset occurrence, velocity range, fixed rows, deterministic histories, prepared/reference agreement, shared initial hashes, symmetric legacy equivalence and checkpoint rejection after changing the lower endpoint.
* [PartialTests](../../tests/test_partial_random.py) cover nonstandard class order, Dsearch counts, nonunit smoothing, held-out isolation, score cache, forced regeneration, history, matched controls, memory and interrupted recovery. Private decoded rows were independently packed in little-endian float64 order and checked against the fixed-row SHA-256 by [audit_group](../../tools/report_partial_panel.py).
* The [historical checker](../../tools/audit_partial_evidence.py) revalidated the 24 old jobs, all ten method means per dataset and paired timing exclusions. No historical scientific values were replaced.
* Four controls on evidence integrity were applied to the current panel. Compare live source and training archive hashes, reconstruct the parent identity from historical verified cases, verify each private group and completion checksum, and compare fresh temporary aggregation against every public derived table and manifest. All 84 cases and 252 group receipts passed, with eight matching exports after newline normalization. All 12 V00 replays preserved initial hashes, scores, winner origins, redraws, resets and budgets. Both-role ensemble accuracy also matched the historical table. All 252 group searches reached five updates. No velocity cases were rerun during recovery.
* The [workbook validation](excel_report_validation.md) documents formula recalculation, record checks and review of the rendered sheets. The recovered workbook was revised for the requested tab names and execution status only.

## Limits

An identical score on this stack does not promise bitwise replay on different hardware or numerical libraries. Compact sums cannot recover all position vectors. Winner origin refers to the retained candidate's generating step. It does not identify the cause of a gain. Q07, equal pair probabilities and final comparator selection remain scientific decisions.
