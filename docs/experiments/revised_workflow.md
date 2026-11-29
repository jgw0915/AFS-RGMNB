# Revised Chapter 3 experiment

The driver reads fingerprinted integer-count datasets. The default configuration
uses the senior’s preserved 20News matrix. Raw 20 Newsgroups messages and the
November 23 extraction demo use a separate reader and protocol.

The [November 30 reproduction guide](november30_reproduction.md) gives the
complete five-fold commands, required data files, frozen release checksums
and measured environment for both 20Newsgroups and RefSeq LSU.

```powershell
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python scripts/run_revised_cv.py --config configs/experiments/20news_revised_dev.json --archive './reference/107-林幸辰' --output outputs/revised-fold0
```

Choose another empty directory to repeat. Add `--all-folds` to evaluate all the
outer folds in the same plan. The reusable `run_cv` API also accepts other
in-memory sparse count datasets, aligned labels, sample IDs and source feature IDs.

### Input formats

Set `source_format` and `source_path` in the configuration, or provide
`--dataset-path` to override the path. Paths in configurations are relative to
the repository root unless absolute. Historical `--archive` configurations remain
supported and locate the document file without requiring other senior datasets.

| Format | Input and integrity checks |
|---|---|
| `preserved_document` | Original senior class/fold/count text with `declared_features` and `source_fingerprint_sha256`. |
| `ranked_fasta` | FASTA (optionally gzip), exact accession-aligned `metadata_path`, `taxonomy_rank` and optional explicit `population_path`. Pin file hashes under `fingerprints.source`, `metadata` and `population`. Included rows need a resolved taxonomy label and an audited identity group. |
| `sparse_counts` | SciPy sparse NPZ, row-ordered `metadata_path` TSV with `sample_id` and `label` plus optional `group_id`, and `feature_ids_path` NPY in matrix-column order. Pin file hashes under `fingerprints.source`, `metadata` and `features`. |

Group membership from input metadata is merged transitively with equal count
vectors. Choose `cv.split_strategy=class_coverage` for a documented cohort with
enough class-pure groups to reserve a group of each class in every role. The
default `sgkf` retains the historical allocation. Use `--folds 0` to run an
integration fold or `--folds 1 2 3 4` to run the remaining folds in an empty
output directory, sharing the same settings and source fingerprints. The
`--controls` flag enables held-out controls and the equal-budget random-search
comparison. See the [November 30 experiments](../../reports/2026-11-30/experiment_validation.md).

| Configuration | Interpretation |
|---|---|
| `cv.n_splits, search_fraction, seed, folds` | Group-disjoint stratified allocation, requested search share of outer training data, root seed and zero-based fold indices |
| `adaptive.n_groups, candidates_per_group, subspace_size` | G independent groups of L draws per round, each containing m distinct fit-observed columns |
| `alpha, epsilon, c0` | Positive MNB smoothing, uniform mixture fraction in (0,1), positive inclusion threshold constant |
| `delta_q, rq, tmax` | Inclusive L1 tolerance in (0,2), consecutive qualifying rounds and iteration limit ≥ rq |
| `pso.n_particles, max_iterations, c1, c2, vmax` | Swarm size, maximum updates after initialization, two positive learning coefficients and speed bound. Inertia is fixed at 0.9. |

Each fold derives separate sampling and PSO seeds from the root seed and fold
index. A single sampling generator advances across all rounds. The PSO stage
spawns one independent stream per final group. Fold selection or execution order
therefore preserves the result for a given fold under the same library versions.

### Artifacts

- `run.json` records the source and configuration hashes, library versions, code revision,
  realized class and group counts, overlap audit, seeds, per-round weights digest and
  candidate accuracies, final source IDs, per-swarm fitness histories, accuracy and elapsed seconds.
- `fold_NN/fold.npz` holds partition row indices into the fingerprinted source, fit columns,
  source feature IDs, initial and terminal updated weights, and held-out predictions.
- `fold_NN/ensemble.npz` stores class order and the historical-best parameters and
  fit-column indices of each member. Reload with `VotingEnsemble.load(path)` and
  predict on `X_new[:, fit_columns]` using the original source dictionary and column order.
- `fold_NN/metrics.json` checkpoints the completed fold immediately after its
  arrays and model are saved.

Model-building time spans JMH initialization through ensemble construction.
Prediction is timed separately. Fold runtime starts before fit-column mapping
and ends after scoring, including enabled controls, before checkpoint writes.
CV runtime includes the common split plan, fold processing and artifact writes.
The CLI also records elapsed time from source loading through result assembly, before writing the final JSON.
Mean and population SD (ddof=0) summarize the K equally weighted fold accuracies only
after all K folds have run. Each development fold retains its own accuracy.
Pooled accuracy is total correct divided by total tested. Report both when
test sizes differ, as they do in the provisional LSU Family experiment.

### Primary comparison

Section 3.5 specifies one fixed chi-square-selected subspace, bootstrap-fitted MNB
members, majority voting, the same occurrence counts, splits and G. Saved fold indices
and fit-column maps can be reused for this comparison. The multiclass contingency-score
aggregation, zero margins, feature cutoff/ties and missing classes in a bootstrap sample
require a reviewed policy before benchmarking. See [Q08](../methodology/open_questions.md).
