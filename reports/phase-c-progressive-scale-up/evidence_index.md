# Claim-to-evidence index

Use the full ID from [status](smoke/status.csv). Join results on id and method, contrasts on id and against. Trace the job in [manifest](smoke/manifest.json) through record.result.groups, feature, outcomes and job.env. Private raw inputs remain local.

|Claim|Implementation and configuration|Evidence|Validation|
|---|---|---|---|
|Both development roles preserve historical identities|[loader](../../scripts/progressive/inputs.py), [pins](../../configs/deployment/phase_c_inputs.json)|[pack provenance](../../scripts/prepare_scale_inputs.py), role hashes and case partition|[test_wrong_partition_rejected_even_for_intact_pack](../../tests/test_progressive.py), preflight|
|B01 and B02 use equal pool and reproducible bootstrap|[fit, rank, bootstrap](../../scripts/progressive/bagging.py), [protocol](experimental_protocol.md)|[S0 ae7bafb3 and 48e67eda](smoke/results.csv), training_rows and columns_sha in manifest|[comparator tests](../../tests/test_progressive_bagging.py)|
|The P05 layout and P06 control share starts|[engine.group](../../scripts/progressive/engine.py), [factors](../../configs/experiments/phase_c_progressive.json)|[S5 5e630dd0 and 6979e5ac](smoke/diagnostics.csv), identical layout and initial_sha per group|test_inertia_pairs_and_legacy_validation|
|At m256 an advantage over B02 is dataset dependent|[paired aggregation](../../scripts/phase_c_report.py), S1 m256|[53471258 and 83b733de](smoke/paired.csv), [findings](research_findings.md)|test_report_from_public_evidence and [independent verifier](../../tools/verify_phase_c_report.py)|
|Recovery and bounded execution|[scheduler](../../scripts/progressive/scheduler.py), [limits](../../configs/deployment/lab_server.example.json)|[engineering](smoke/engineering.csv), [ledger](experimental_schedule.csv)|test_member_resume_and_validation_isolation, test_cli_worker_resume_verify_and_propose|
|Workbook reproducible without observations|[generator](../../scripts/generate_phase_c_excel.py), local smoke flag|[workbook checks](excel_report_validation.md)|[clean clone](implementation_validation.md)|

See the [code map](implementation_changes.md) for commits, [observations](research_observations.md) for alternative explanations and [reproduction guide](reproduction_guide.md) for commands.
