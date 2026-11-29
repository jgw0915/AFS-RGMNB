# November 30 implementation and handoff

Started at 02:11 Taiwan time on a clean `experiment/revised-method-diagnostics`. The remote `main` query returned `e9a10817ef979858e67a11c48d90c3b370297eb8`. Created `experiment/dna-taxonomy-validation-20261130` from that revision. Protocol freezes were committed locally before scoring in `aa97a22` for 20News and `9a8f3a6` for LSU. Commit `9512c14` records the original local delivery after the runs. The email remains a draft.

## Changes

| Paths | Change |
|---|---|
| `configs/experiments/20news_20261130_v1.json`, `configs/experiments/ncbi_lsu_family_20261130_v1.json` | Frozen source identities, paths, digests, development settings and split protocols. |
| `src/afs_rgmnb/data/taxonomy.py`, `src/afs_rgmnb/data/splitting.py` | Explicit seven-rank parsing, strict ranked TSV access, transitive identity groups and an opt-in class-coverage allocation. Historical schema and default SGKF remain supported. |
| `src/afs_rgmnb/experiments/datasets.py`, `src/afs_rgmnb/experiments/runner.py`, `src/afs_rgmnb/experiments/test_controls.py`, `scripts/run_revised_cv.py` | Direct archive count, ranked FASTA and sparse NPZ support. Fingerprint and alignment checks, controls, per-fold checkpoints and supplemental metrics. |
| `scripts/prepare_refseq_lsu.py`, `scripts/audit_barcode_reference.py` | Accession reconciliation, official ranked metadata, integer 8-mer inventories and group feasibility evidence. |
| `tests/test_ranked_experiments.py` | Seven new unit or integration tests. They cover ranks/placeholders, exact accession joins, 8-mer counts, group links, split feasibility, sparse aligned inputs, direct FASTA CLI, control replay, test isolation and exactly three PSO calls. The existing stage-order tests still instrument JMH, all adaptive rounds, all PSO calls, ensemble construction and held-out prediction. |
| `scripts/summarize_weekly_20261130.py`, `reports/2026-11-30/` | Reproducible CSV and Traditional Chinese PDF, the technical reports and email draft, plus two derived tables for class-level results and Family exclusions. |
| `docs/experiments/revised_workflow.md` | Input format, group allocation and restart documentation for the generalized runner. |

## Local inputs and commands

All FASTA, metadata, source headers, row selections, counts and model artifacts are ignored under `data/raw/`, `data/extracted/` or `outputs/`. Retain the downloaded snapshots. The targeted-loci and taxonomy FTP URLs can serve newer snapshots in future. [Exact source receipts and hashes](dna_taxonomy_inspection.md).

With the three documented downloads in place, use Python 3.12.7 and the versions recorded in [experiment validation](experiment_validation.md) to replay the measured environment. Biopython 1.88 was used for the GenBank audit. `remotezip` 0.12.6 opened the official MIDORI2 archive selectively. ReportLab 4.4.10 and FontTools generated the PDF, and PyMuPDF 1.26.7 rendered it. These are local audit and PDF dependencies. The classification dependencies in `requirements.txt` were left intact.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
python scripts/prepare_refseq_lsu.py --source-dir data/raw/2026-11-30/ncbi --output data/extracted/2026-11-30/ncbi-family
python scripts/audit_barcode_reference.py --dataset unite --input data/raw/2026-11-30/unite-10.2.tgz --output data/extracted/2026-11-30/unite-final
python scripts/audit_barcode_reference.py --dataset midori --input data/raw/2026-11-30/MIDORI2_LONGEST_NUC_GB274_CO1_RAW.fasta.gz --output data/extracted/2026-11-30/midori-final
python scripts/summarize_weekly_20261130.py
python -m unittest discover -s tests -v
python tools/check_thesis_spec.py
git diff --check
git status --short
```

The audit commands expect fresh output directories. Preserve the existing verified directories and use a new path on retry. The generalized runner accepts `--dataset-path` or a configured `source_path`. Legacy `--archive` looks up only the preserved 20News count file. For `ranked_fasta`, supply fingerprinted standardized TSV and optionally a fingerprinted explicit population file. For `sparse_counts`, supply a fingerprinted sparse SciPy NPZ, row-ordered TSV with `sample_id` and `label` plus optional `group_id`, and a fingerprinted NumPy NPY feature-ID vector in column order. Use exact fingerprints of the original artifacts. See [the experiment commands](experiment_validation.md#reproduction).

The LSU experiment population was also saved in ignored `data/extracted/2026-11-30/lsu-family-counts/`. It contains the 9,103 × 65,536 int32 CSR matrix with 8,566,903 stored counts, a row-aligned TSV, original feature IDs and a local `sparse_counts` config. Loading those files through the sparse adapter reproduced the raw adapter's matrix, labels, sample IDs, feature IDs and groups exactly. The reported measurements use the FASTA config.

## Validation record

- Before coding, all 115 tests passed and the 13 reviewed thesis file fingerprints matched a clean sibling project at `059f00b643fd4e94ad0c8eb49b05ac2d9dd6be44`. All 122 final tests passed in the measured environment and in an isolated Python 3.12.7 environment with the exact library versions in `requirements.txt`. The final read-only thesis check again matched all 13 fingerprints. The remote Python 3.10 CI workflow was not run.
- Both real evaluations completed 5/5 folds. 20News gave 9.17% mean accuracy and 3.93 s mean build. RefSeq LSU Family gave 4.07% and 8.59 s. The document control run reproduced every primary prediction. The DNA class-coverage refactor reproduced every split audit after the experiment.
- Both raw-data ignore directories and the model output ignore rule were verified with `git check-ignore -v`. Staging was reviewed by file name. Only source, tests, settings and derived report files were staged.
- The one-page A4 PDF was rendered to `outputs/2026-11-30/weekly_summary_render.png` and visually checked. Text extraction reproduced representative Traditional Chinese headings and both reported accuracies from the embedded Noto Sans TC font.

## Documentation and publication review

The saved ten fold checkpoints, original configurations and input SHA-256
digests were checked without rerunning the classifiers. The 72 results CSV
rows and 5,670 per-class rows were reconciled to those records. The three
candidate rows were reconciled to the full-source audit JSONs. The candidate
CSV gained an explicit link reference to the detailed seven-rank coverage
table. The existing PDF was reopened, rendered at 150 dpi and checked for
legibility, A4 size and matching Traditional Chinese text and measurements.
Its SHA-256 remains
`7b1d0a5fa2580674093f2f529cd457a69a49279403a609efa77deeba472b822e`.

The CSVs were decoded with strict UTF-8, carry the UTF-8 BOM, and parsed
with consistent fields and row counts. The encoding follows Microsoft's
Excel guidance. A desktop Excel installation was unavailable for a live
import check. [Microsoft Excel UTF-8 guidance](https://support.microsoft.com/en-us/excel/opening-csv-utf-8-files-correctly-in-excel).

The [reproduction and server deployment guide](../../docs/experiments/november30_reproduction.md)
documents required private transfers and exact public input acquisition.
Windows Server 2012 remains unverified.

## Decisions for advisor review

Confirm the provisional Family cohort and a group protocol that better distributes large genera while retaining every eligible record. Review cross-genus similarity and partially overlapping marker fragments before a formal evaluation. The release counts and compact reference exports leave some specimen and study dependencies unresolved. UNITE and MIDORI2 were audited and split-tested, with no classifier results claimed on those sources. MIDORI2 LONGEST has too few records per species for species-level five-fold evaluation. Keep the fitted controls, investigate the high PSO reset and vote-tie rates at frozen budgets, and resolve Q08 before implementing the primary Chi-square + Bagging-MNB comparator.
