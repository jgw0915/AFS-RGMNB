# Method versions

## Phase C progressive benchmark · experimental implementation

The [numerical revision](https://github.com/jgw0915/AFS-RGMNB/commit/2d919cde5833229603247ba9040626306fef7f68) adds the [bounded study](../../reports/phase-c-progressive-scale-up/README.md), separate inertia diagnostic, matched and independent Bagging settings, and active-v2 timers. The [server guide](../deployment/LAB_SERVER_EXECUTION_GUIDE.md) pins the tested distribution. The [comparator](../../reports/phase-c-progressive-scale-up/bagging_mnb_specification.md) remains provisional under Q08. The six smoke cases do not select a final method, velocity interval or deployment scale.

## Independent velocity bounds • development checkpoint

[63cc2ab1450ac936d0eb0df1401f250e9719868f](https://github.com/jgw0915/AFS-RGMNB/commit/63cc2ab1450ac936d0eb0df1401f250e9719868f) freezes the [seven-interval study](../../reports/partial-random-mnb-velocity-study/README.md). The original symmetric vmax API and both annotated releases remain intact. Explicit velocity_lower_bound and velocity_upper_bound replace vmax together for an asymmetric interval. Q07 remains unchanged. This study adapts the positive velocity range from 何政賢 (2024). It does not establish a new thesis default. See [math](../../reports/partial-random-mnb-velocity-study/mathematical_specification.md), [findings](../../reports/partial-random-mnb-velocity-study/research_findings.md) and [verification](../../reports/partial-random-mnb-velocity-study/implementation_validation.md).

## total_random · total-random-mnb-v1.0

Tag target `8b6753b38026936bdc634dfd37d79a434139daf8`. Consolidated source at 8453b064e3942b50b2be86649dbb24eb5dda69e4. The annotated tag adds verification documentation only. December 11 manuscript, SHA-256 2964127ba4afec1d34a9d62fac4bc0f303f2cc9d044ef2c678b02d19478e0e72. Equations 3.1–3.20. Full M(1+m) coordinates, M+1 normalized independent-uniform blocks, synchronous Dsearch PSO (.9 inertia, Q07 full reset), G historical winners and equal hard voting. Legacy configurations default to this method.

[Verification](../../reports/partial-random-mnb/total_random_version_verification.md) covers 152 passing tests including 10 independent numerical fixtures, all four corrections, corrected five-fold evidence per dataset and the Phase B replay. High reset rates, Q01/Q07, provisional cohorts and comparator decisions limit interpretation. See [open questions](open_questions.md).

## partial_random · partial-random-mnb-v1.0

Tag target `0f87db8801cc80d3300cf6f8b7f7cf162eb2be76`. This is a validated implementation checkpoint. It does not indicate scientific superiority. Both variants remain available on main. The [proposed revision](partial_random_mnb_specification.md) postdates the December 11 PDF above. The thesis project and original mapping remain unchanged.

Keep (3.1)–(3.13) and (3.20). Draw one uniform pair per swarm. Search M priors and two length-m rows (M+2m coordinates, M+2m−3 free). Estimate the other conditional rows with Laplace smoothing on Dsearch inside each subset. Use normalized open uniforms and the same synchronous PSO and Q07 repair on just the searchable coordinates. Retain complete MNB models and equal voting. Detailed and compact paths share the optimizer.

[Implementation checks](../../reports/partial-random-mnb/implementation_validation.md) cover 162 tests including independent score equivalence, selected-class stability, resets, matching and recovery. [Development evidence](../../reports/partial-random-mnb/research_findings.md) is reported separately from this tag. Dsearch reuse, choice of pair policy, limited overlapping splits, the provisional LSU cohort and unresolved comparator prevent confirmatory interpretation. The [revision map](../../reports/partial-random-mnb/equation_change_mapping.md) separates algebra changes from notation. The original implementation and all earlier reports remain in the history.
