# Specification to implementation

The velocity code entered at [a407d1c](https://github.com/jgw0915/AFS-RGMNB/commit/a407d1c85b9c4b12a0be4863692e711d7436c756). [d0683e7](../../tests/test_velocity.py) adds tests. The executed code and scheduler are frozen at [63cc2ab](https://github.com/jgw0915/AFS-RGMNB/commit/63cc2ab1450ac936d0eb0df1401f250e9719868f). The [mathematics](mathematical_specification.md) and [validation record](implementation_validation.md) describe their scope. Names in the test column refer to tests/test_velocity.py unless qualified.

| Rule | Source and entry point | Test or receipt check |
|---|---|---|
| Shared feature construction (3.1–13) | [adaptive_search.search_subspaces](../../src/afs_rgmnb/methods/adaptive_search.py) and [execute](../../scripts/run_velocity.py) | test_revised_workflow.py and all three ordered subspace hashes per case |
| One pair, fixed rows, probability blocks (3.14–16) | [PartialLayout.estimate, draw, normalize, decode and PartialScorer.scores](../../src/afs_rgmnb/methods/partial_random.py) from Partial v1 | test_partial_random.test_layout_draws_and_hand_estimates and test_fixed_cache_bitwise_reference_and_dynamic_priors |
| Explicit velocity range | [PSOConfig.__post_init__, bounds, _initialize_particle](../../src/afs_rgmnb/methods/pso.py) | test_ambiguous_missing_nonfinite and test_legacy_and_reference |
| Synchronous equation (3.19), redraw, Q07 | [pso._velocity_candidate, _move_swarm, optimize_mnb](../../src/afs_rgmnb/methods/pso.py) | test_redraw_and_positive_decrease, test_legacy_and_reference, test_independent_math_audit.py |
| Accepted movement versus reset | [movement.movement](../../src/afs_rgmnb/methods/movement.py) and compact step history | test_redraw_and_positive_decrease and [block totals](directional_search_diagnostics.csv) |
| Matched controls and (3.20) | [random_budget_control](../../src/afs_rgmnb/experiments/diagnostics.py), [VotingEnsemble.predict](../../src/afs_rgmnb/methods/ensemble.py), runner score | test_partial_random.test_trajectory_history_and_random_control, V00 both-role checks |
| Resume and identities | [swarm_contract and compact_swarm](../../src/afs_rgmnb/experiments/scalable.py), [Checkpoints](../../src/afs_rgmnb/experiments/checkpoints.py) | test_bounds_bind_resume and [verify_velocity_receipts](../../tools/verify_velocity_receipts.py) |

## API and reproducibility

Use either positive finite vmax for symmetric bounds or both velocity_lower_bound and velocity_upper_bound with positive finite width. Supplying both modes, omitting an endpoint, booleans and reversed or nonfinite ranges fail validation. The default method remains total_random. The [study settings](../../configs/experiments/velocity.json) map Vxx to two numbers. execute expands them to explicit fields. Inertia, pair size and Dsearch are recorded design constants, not extra tuning switches.

Drawing the pair consumes a separate stream. Legacy position and velocity draw order is preserved. Matched initial velocities use an affine map of the same uniforms. A different number of redraws or resets consumes different random numbers later. Independent controls use their own stream. No optimizer random draw is used to measure diagnostics. Additional diagnostics are collected in the compact Partial path. Full particle vectors are excluded from the public tables.

The shared compact contract includes resolved bounds and configuration. The study uses Phase B atomic receipts with an outer identity covering the row, code/environment, plan and schedule hashes, base configuration, sources, roles and historical swarm contracts and initial hashes. Group bodies also contain actual bounds and row fingerprints. A changed contract must fail, even if an old file name matches. Old code and historical receipt readers are preserved. Settings compatibility does not imply cross-version checkpoint interchange.

[Exporter](../../tools/export_velocity.py) 06427e5 verifies group bodies and decoded blocks and emits the derived files. [Recovery verification](../../tools/verify_velocity_receipts.py) 9af7900 additionally reconstructs the expected outer identity and checks a temporary export. [Generator](../../scripts/generate_partial_random_velocity_excel_report.py) 200e6ef and [workbook verification](../../tools/verify_velocity_excel.py) require only published data. No changes to the original releases, original feature equations or thesis files.
