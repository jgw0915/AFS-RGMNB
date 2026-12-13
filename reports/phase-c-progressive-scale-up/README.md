# Phase C · Progressive scale-up and Bagging MNB

**Desktop verification complete. SERVER_RUNTIME_VALIDATION_PENDING.** Six local cases and 60 method measurements cover S0, one larger S1 setting and S5, all at unit 101 and seed 42. No laboratory task has been started. The bounded full reference schedule has 372 cases. Never interpret the local comparison as a completed scale-up.

**[實驗室主機操作手冊](../../docs/deployment/LAB_SERVER_EXECUTION_GUIDE.md)** · [先導報告 Excel](smoke/AFS-RGMNB_Phase_C_規模擴增與Bagging比較實驗報告.xlsx) · [Local findings](research_findings.md) · [Evidence index](evidence_index.md)

At m=256 the proposed PSO ensemble beat matched Chi-square Bagging on LSU only. Ordinary Bagging was more accurate and faster on both datasets. The fitted adaptive control beat the proposed ensemble in all four local contrasts. Retain these controls when deciding whether to scale further.

## Follow the evidence

- [Questions](study_overview.md), [mathematics](mathematical_specification.md), [Bagging choices](bagging_mnb_specification.md), [protocol](experimental_protocol.md), [design](../../configs/experiments/phase_c_progressive.json), [scheduled cases](experimental_schedule.csv)
- [Implementation](implementation_changes.md), [validation](implementation_validation.md), [resources](resource_estimation.md), [host evidence](server_compatibility_validation.md), [reproduction](reproduction_guide.md)
- [Manifest](smoke/manifest.json), [case results](smoke/results.csv), [means](smoke/summary.csv), [paired differences](smoke/paired.csv), [wins and losses](smoke/comparisons.csv), [diagnostics](smoke/diagnostics.csv), [resources measured](smoke/engineering.csv), [completion](smoke/status.csv)
- [Report checks](excel_report_validation.md), [observations](research_observations.md), [limits and next steps](limitations_and_next_steps.md), [intake](baseline_review.md), [GitHub verification](publication_verification.md)

Next operator action is the server preflight followed by the S0 smoke. Keep all packs and row-level checkpoints private. Publish only separately reviewed numerical exports.
