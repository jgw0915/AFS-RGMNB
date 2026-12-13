# Partial Random MNB velocity study

**84 of 84 development cases verified.** The original runs are complete. [Recovery status](resume_status.md) records the interrupted publication and later checks. No pending training, Dtest evaluation or Phase C activity.

[Professor workbook](AFS-RGMNB_部分參數隨機生成與PSO速度限制實驗報告.xlsx) · [Weekly report](weekly_summary_zh-TW.md) · [Unsent draft](email_draft_zh-TW.md) · [Thesis proposal](thesis_revision_proposal.md)

V06 raised mean accuracy relative to V00 on both datasets, but beat equal-budget search in only two of six LSU cases. V05 regenerated every particle on every update. No configuration exceeded the prior-only diagnostic on mean validation accuracy. These overlapping development splits cannot establish a final velocity choice.

* Start with the [overview](study_overview.md), [nine findings](research_findings.md), [observation log](research_observations.md) and [limitations](limitations_and_next_steps.md).
* Trace the [independent audit](../partial-random-mnb/independent_audit.md), [senior thesis reference](senior_thesis_parameter_reference.md), [math](mathematical_specification.md), [implementation](implementation_changes.md) and [test evidence](implementation_validation.md).
* Read the [protocol](experimental_protocol.md), [frozen order](experiment_schedule.csv), [settings](../../configs/experiments/velocity.json) and [manifest](experiment_manifest.json).
* Inspect [14 setting summaries](summary.csv), [252 arm rows](experiment_results.csv), [420 paired comparisons](paired_comparisons.csv), [timers](runtime_memory_comparison.csv), [velocity counts](velocity_diagnostics.csv), [block statistics](directional_search_diagnostics.csv) and [winner origins](winner_provenance.csv).
* Follow the [evidence index](evidence_index.md), [reproduction guide](reproduction_guide.md) and [Excel validation](excel_report_validation.md). All 17 editable figures are embedded in the workbook. No external image directory is required.
