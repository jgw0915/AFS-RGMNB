# Thesis implementation roadmap

## Phase C progressive development

- [x] Implement S0–S8, the provisional comparator and inertia control. Verify six local cases and [rebuild the report](reports/phase-c-progressive-scale-up/reproduction_guide.md).
- [ ] Follow the [server guide](docs/deployment/LAB_SERVER_EXECUTION_GUIDE.md) for the actual host smoke, then S0 full, S1 screening and full.
- [ ] Review validation, time and resources before each carry-over. Return sanitized results for independent checks before interpreting interactions.

## December 14

- [x] Independently audit both releases and [verify GitHub consolidation](reports/partial-random-mnb/github_publication_verification.md).
- [x] Verify all 84 [velocity experiments](reports/partial-random-mnb-velocity-study/README.md), deliver the [workbook](reports/partial-random-mnb-velocity-study/AFS-RGMNB_部分參數隨機生成與PSO速度限制實驗報告.xlsx) and record [reproduction steps](reports/partial-random-mnb-velocity-study/reproduction_guide.md).
- [ ] Discuss [positive velocities, prior-only and inertia-only controls](reports/partial-random-mnb-velocity-study/limitations_and_next_steps.md) before considering a larger update budget. See the [proposed thesis changes](reports/partial-random-mnb-velocity-study/thesis_revision_proposal.md).

- [x] Consolidate compatible histories on main and preserve unpublished Phase C work.
- [x] Verify and tag Total Random MNB against the December 11 manuscript.
- [x] Implement and numerically test Partial Random MNB, matched controls and checkpoint recovery.
- [ ] Review [paired development evidence](reports/partial-random-mnb/research_findings.md), uniform class selection, Dsearch reuse and Q07 with the advisor.
- [ ] Once approved, apply the [revision proposal](reports/partial-random-mnb/equation_change_mapping.md) in the separate thesis project.
- [ ] Finalize independent evaluation and Q08 before confirmatory experiments. Keep the unrestricted grid paused.

## Phase B execution readiness

- [x] Publish the verified Phase A development branch and preserve the archived trials.
- [x] Validate compact sequential PSO against both frozen five-fold results.
- [x] Measure the desktop CPU ladder and verify checkpoint recovery and worker ordering.
- [x] Generate the full inventory and staged schedules without launching the grid.
- [ ] Probe the exact lab host and complete its own pinned-environment smoke tests.
- [ ] Review LSU replication, the PSO boundary interpretation and validation design.
- [ ] Obtain explicit selection, host approval and resource budget for larger runs.

See the [measured desktop envelope and gate status](reports/phase-b-scalability-readiness/scale_up_readiness_decision.md).

## Completed and verified

- [x] Read active sibling thesis, resolve Chapter 3 equations and included notation.
- [x] Archive-wide Git protection; original reference projects remain read-only.
- [x] Equation-to-module mapping, scientific questions and read-only fingerprint check.
- [x] Recover modular count-extraction package and legacy compatibility wrapper.
- [x] Three original multiclass count sources read with strict schema validation.
- [x] November 16 Markdown report, Chinese professor summary and unsent email draft.
- [x] Configurable hyphen-preserving document tokenizer, stoplist and Porter variants.
- [x] Explicit all-record sampling, class filters, duplicate policies and split preflight.
- [x] Baseline 11 tests preserved; expanded suite covers counts, decoding and exclusions.
- [x] Verified Chapter 3 JMH, initial weights, inclusion updates, L1 change and
  sequential fixed-m sampling; 9 numerical tests (41 total local tests).

## November 30 development delivery

- [x] Acquire and audit NCBI RefSeq Fungal LSU, UNITE Fungi ITS 10.2 and MIDORI2
  GB274 nucleotide COI LONGEST. Record seven-rank coverage, observed 8-mer
  dimensions and grouped split eligibility in the [taxonomy audit](reports/2026-11-30/dna_taxonomy_inspection.md).
- [x] Freeze and complete five folds on the preserved 20News topic counts
  (18,828 records, 20 labels, 9.17% mean accuracy, 3.93 s mean build).
- [x] Freeze and complete five folds on the provisional RefSeq LSU Family
  cohort (9,103 records, 169 families, 4.07% mean accuracy, 8.59 s mean build).
  Keep its unequal held-out fold sizes and 3.53% pooled accuracy visible.
- [x] Measure fitted MNB and equal-budget independent random-search controls on
  the same partitions. Preserve configuration order, saved measurements and
  [reproduction commands](docs/experiments/november30_reproduction.md).
- [x] Verify the [advisor PDF](reports/2026-11-30/weekly_summary_zh-TW.pdf),
  comparison and result tables and the [email draft](reports/2026-11-30/email_draft_zh-TW.md).

## Mathematical audit and corrections

- [x] Publish the independent Chapter 3 audit and PSO reset analysis.
- [x] Stabilize the weighted JMH complement and near-equality KL, enforce the
  open probability domain in both parameter blocks, and count voting ties in
  declared class order. See [correction validation](reports/mathematical-audit/correction_validation.md).
- [ ] Resolve the all-zero JMH policy and exact valid-position and repair
  interpretation. Review whole-particle resets, velocity bounds and whether
  to propose another probability-space parameterization.

## Remaining research and deployment

- [ ] Improve the effectiveness of randomly initialized MNB parameter search.
  Review particle resets, vote ties and the gap to fitted MNB.
- [ ] Evaluate PSO against equal-budget independent random search under a
  reviewed replication design. The November 30 control ordering differs by dataset.
- [ ] Review biological independence, cross-genus near-similarity, specimen and
  study dependence, and the taxonomy eligibility protocol. Review the unequal
  LSU fold sizes before formal comparison.
- [ ] Obtain advisor approval for the provisional LSU Family cohort.
- [ ] Resolve Q08 and finalize the Chi-square + Bagging-MNB comparator.
- [ ] Run formal Chapter 4 comparisons with agreed cohorts, validation design,
  tuning boundaries and repeated seeds.
- [ ] Verify the actual Windows Server 2012 system, Python environment and
  dependencies before reporting compatibility.

## November 16 historical checkpoint

- [x] Independently export/reload all three matrices; full distributions,
  runtime/memory, source fingerprints and two-page professor PDF visually verified.
- [x] Review and checkpoint report/data changes locally (historical checkpoint).

## Pre-PSO milestone (continued November 17)

- [x] Stable canonical sparse-vector groups, including conflicting-label groups.
- [x] Group-disjoint outer/nested SGKF; all classes/rows retained; realized class
  deviations, source IDs, group/sample overlaps and all five fold plans audited.
- [x] Dfit-only observed columns and consistent original-feature-ID mapping.
- [x] Subspace-normalized MNB (3.7)-(3.8), empirical priors and reusable scoring.
- [x] G×L candidates, once-per-fit JMH, Dsearch accuracy and deterministic first ties.
- [x] Synthetic end-to-end coverage; **68 tests pass**, including all previous41.
- [x] Full20News smoke and repeat with pinned dependencies:12 models,3 selected
  subspaces; test unscored; full logs/artifacts local and ignored.
- [x] Four requested derived reports in `reports/2026-11-16/`; professor report unchanged.
- [x] User-authorized branch push; Python 3.10 GitHub Actions passed all68tests
  on d3a44f8 ([run44007208985](https://github.com/jgw0915/AFS-RGMNB/actions/runs/44007208985)).

## Scientific or source blocks

- Raw 20News text was not recovered in the 107 archive. New 100/104 nucleotide
  sources and archived lineages are now inspected; current rank reconciliation,
  biological grouping and the bridge to 107 count rows/features remain unresolved.
- The 107 gene class codes/names alone do not establish a consistent Family or
  Genus target. New headers require explicit schema and unresolved-label handling.
- Classes with two records cannot be present in fit/search/test simultaneously.
  The archived full gene populations still need a reviewed eligibility protocol.
- Exact identical vectors now remain group-disjoint without label repair;
  near duplicates and historical upstream preprocessing still limit benchmark claims.
- Exact historical stoplist/stemmer and DNA feature-ID-to-sequence order are unknown.
- Active Chapter 3 does not define all-zero JMH normalization; main baseline's
  multiclass chi-square aggregation and final hyperparameter settings need review.

## Random MNB and PSO milestone (November 17)

- [x] Independent Uniform(0,1) initialization and block normalization, not empirical
  warm starts or Dirichlet substitution; stable M(1+m) serialization.
- [x] Exact synchronous PSO with fixed .9 inertia, scalar per-particle rhos,
  boundary redraw/reset, historical-best retention and exact-position convergence.
- [x] Q07 addition/strict pre-normalization (0,1) interpretation explicitly recorded.
- [x] One fresh PSO per selected group; sparse search-only fitness; no test scoring.
- [x] 25 new numerical/integration tests; all 93 local tests pass with pinned libraries.
- [x] Three-swarm 20News smoke and identical repeat, saved-model Dsearch checks,
  full histories, boundary counters, runtime/memory and source fingerprints.
- [x] Gene taxonomy evidence and small-class protocol requirements documented;
  full genes have 419/581 classes with fewer than five count-vector groups.
- [ ] New-code remote Python 3.10 CI for this local milestone, when publishing is authorized.

## November 25 revised workflow

- [x] Review revised Chapter 3, notation and Figure 3.1 against the compiled thesis.
- [x] Finish adaptive search before random initialization, run G independent swarms
  on the stopping round’s subspaces, construct one hard-vote model and score Dtest.
- [x] Test stage order, fit/search/test isolation, ties, convergence/reset,
  same-seed replay, serialization and full-fold aggregation.
- [x] Run and repeat one preserved 20News development fold. Record the measured
  workload, predictions and timings in the [validation report](reports/2026-11-25/revised_method_validation.md).
- [ ] Compare the separately named timestamped PDF if supplied.
- [ ] Review Q08 with the advisor before implementing the primary comparator.
  Use common fold indices, count inputs and G members.
- [ ] Agree on tuning, repeat seeds and rare-class eligibility before formal
  cross-dataset accuracy/runtime comparisons and Chapter 4 tables.

## November 26 performance diagnostics

- [x] Replay the verified fold and compare Dsearch predictions of full-feature,
  fitted-subspace, initial-particle and PSO models under the same mapping.
- [x] Complete 49 controlled executions and record all configurations, swarm
  behavior and timings. Reproduce the first phase with
  `python scripts/run_search_diagnostics.py --archive './reference/107-林幸辰' --output outputs/diagnosis/ofat`.
  The [run guide](README.md#diagnose-20news-search-accuracy) includes follow-up and reporting commands.
- [x] Prepare sparse class/term document frequencies, reproducible bootstrap
  indices and the [Q08 proposal](reports/2026-11-26/baseline_protocol_proposal.md).
- [x] Carry the lower-cost [provisional configuration](reports/2026-11-26/hyperparameter_sensitivity.md)
  into the frozen November 30 development evaluations with fitted and equal-budget controls.
- [ ] Agree on the independent validation design and comparator before formal
  comparisons. The higher-cost configuration remains a development option.

## Reference and data-storage inspection (November 17)

- [x] Protect the moved `reference/` tree and inspect both added senior folders
  read-only; recover nucleotide sources, archived ranks and historical filtering.
- [x] Audit unique FASTA/text populations, IDs, ambiguity, duplicates, full-source
  8-mer inventories and limits of current grouped allocation.
- [x] Read/render all four Week 16 PDF pages; list all 30 dataset table entries,
  distinguish binary/TF-IDF variants and check primary sources for the shortlist.
- [x] Create protected `data/raw/`, `data/extracted/` and tracked storage README.
- [x] Download official small UCI Splice source and audit integer DNA 8-mers:
  3,190 rows / 3 classes / 47,888 full-source observed features; all five current
  exact-count-vector-group-disjoint split plans pass without dropping rows/classes;
  source-ID/biological grouping still needs review; no model run.
- [ ] Review raw gene labels/accession joins and a defensible grouping/allocation
  protocol; sequence recovery does not by itself make rare-class splits feasible.
- [ ] Acquire and audit selected raw document candidates (20News, BBC, AG News)
  with Dfit-only vocabulary; source-page verification is not local validation.
