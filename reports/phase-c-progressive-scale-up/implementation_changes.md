# Specification to implementation

All paths below are repository relative. [Configuration](../../configs/experiments/phase_c_progressive.json) and [deployment defaults](../../configs/deployment/lab_server.example.json) select the frozen design. Tests are in [test_progressive.py](../../tests/test_progressive.py) unless indicated.

|Rule|Implementation|Revision|Check|
|---|---|---|---|
|Presence weighting, zero margins and ranking|scripts/progressive/bagging.py chi_scores, rank|9962b5f|[test_weighted_presence](../../tests/test_progressive_bagging.py)|
|Sample with replacement, missing classes, hard vote|same file bootstrap, fit, predict, vote and engine.benchmark|9962b5f, 8e27855|test_bootstrap_and_vote, test_missing_class_count_smoothing, test_spawn_all_arm_sets|
|Training-only transfer|scripts/prepare_scale_inputs.py main and scripts/progressive/inputs.py load|c681eb5|test_wrong_partition_rejected_even_for_intact_pack, four live partition checks|
|Dfit JMH through final candidate round|scripts/progressive/engine.py adaptive → src/afs_rgmnb/methods/adaptive_search.py search_subspaces|8e27855, 2d919cd|test_member_resume_and_validation_isolation|
|Random vectors, cached rows, matched P04|engine.group → src/afs_rgmnb/experiments/scalable.py compact_swarm → methods/partial_random.py PartialLayout.estimate, draw, decode and PartialScorer.scores, experiments/diagnostics.py random_budget_control|8e27855 reuses d410770|test_inertia_pairs_and_legacy_validation, test_member_resume_and_validation_isolation|
|P02 and P06, V06 with Q07|engine.prior_search and InertiaOnly → src/afs_rgmnb/methods/pso.py _initialize_particle, _velocity_candidate, optimize_mnb|8e27855|test_inertia_pairs_and_legacy_validation and [velocity tests](../../tests/test_velocity.py)|
|Frozen design, identity and CLI|scripts/progressive/design.py variants, jobs, environment and scripts/run_scale_up.py main|c681eb5, 8e27855, 2d919cd|test_plan_profiles_are_dry_and_reusable, test_invalid_cli_and_settings|
|Resource checks and atomic recovery|scripts/progressive/scheduler.py preflight, capacity, run, worker, receipt, check → src/afs_rgmnb/experiments/checkpoints.py Checkpoints and run_lock|8e27855|test_missing_input_lock_and_capacity, test_cli_worker_resume_verify_and_propose|
|Paired estimates, Excel and package integrity|scripts/phase_c_report.py aggregate, validate, write_report, scripts/generate_phase_c_excel.py build, tools/verify_phase_c_report.py verify|1db4a74|test_pending_status_and_export, test_report_from_public_evidence|
|Calibration|tools/plan_phase_c_resources.py schedule, seconds|e3bbf62|[enumeration](experimental_schedule.csv) and [measured engineering records](smoke/engineering.csv)|

## Identity and recovery

The numerical implementation uses the latest Git change to the progressive modules, CLI, historical numerical package, design and input pins plus a digest of their tracked contents. It requires clean sources. Environment identity includes architecture, processor string, OS, Python, numerical dependency versions and threads. Job identity adds source and partition digests, dataset, unit, root, hyperparameters, arms, optional lineage, level and stage. A second identity omits only stage, level and lineage for identical work. Screening and full naturally share seed 42. Changing G can change feature selection. No prefix shortcut is used. Member receipts check feature hashes, seed and ordered pair/fixed-row metadata. No independent inheritance of a changed swarm.

Guarded atomic records cover benchmark arms, each adaptive round with RNG, and each full group of controls. Only local member checkpoints hold row-level predictions. Export removes class labels from layout metadata and omits predictions, data and models. Source and component hashes detect accidental corruption. They are not signatures. Use trusted transfers and verify the external file hash independently. Incompatible environment receipts fail closed. Interrupted active members restart at the last complete group.

## Timing definition

At 2d919cd active-v2 measures elapsed feature construction through weighting, convergence and history materialization, pausing for checkpoint writing and resource checks. The active per-method total is shared feature time counted once plus member training, winning model decoding and assembly. B includes pool setup, ranking as applicable, bootstrap and parameter estimation. P01 includes fitting. P02 includes fitted Dsearch rows and prior search. P03 and P04 charge shared fixed/cache preparation, initialization and initial fitness, adding the extra control for P04. P05 and P06 use inclusive optimizer time. These component timers overlap, so do not sum columns. Prediction separately sums validation member inference and the vote. Ensemble Dsearch rescoring, auxiliary diagnostics outside training, packing, input verification and scheduler overhead are excluded. Case wall time includes competing methods and I/O. Timers on resumed cases are excluded from means and paired time deltas.
