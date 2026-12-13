# Reproduce or inspect the study

Run PowerShell from the repository root. The [manifest](experiment_manifest.json) records the executed study commit and environment. The current documentation revision also contains downstream verification and Excel scripts. Use a separate checkout for rebuilding artifacts. Do not write a new run into the original receipt directory.

## Public tables and editable figures

Only Python and two report libraries are needed. These scripts import no project model code. The [generator](../../scripts/generate_partial_random_velocity_excel_report.py) reads the current report CSVs and manifest and three historical CSVs from reports/partial-random-mnb. The published workbook may be verified before generating anything. Regeneration writes the same workbook filename.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install XlsxWriter==3.3.6 openpyxl==3.1.5
python tools/verify_velocity_excel.py
python scripts/generate_partial_random_velocity_excel_report.py
python tools/verify_velocity_excel.py
Import-Csv reports/partial-random-mnb-velocity-study/summary.csv | Format-Table dataset,config,n,accuracy,accuracy_sd,build_s,build_s_sd
```

This regenerates the nine worksheets, summary tables and all 17 native figures. No external chart files are required. Creation metadata and the displayed report date may change. To repeat the independent Excel cache check, open the generated file read-only in desktop Excel, calculate fully and save a separate calculated copy. With that copy saved as outputs/recalculated.xlsx run `python tools/verify_velocity_excel.py outputs/recalculated.xlsx`. See [validation](excel_report_validation.md).

## Test the code

Use a clean Python 3.10 environment and requirements.txt for the repository CI stack. For the measured Windows study stack use the following in a Python 3.12.7 environment. Separate the two environments.

```powershell
python -m pip install numpy==2.4.3 scipy==1.17.1 scikit-learn==1.9.0 nltk==3.9.2 psutil==7.2.2 threadpoolctl==3.6.0
python -m pip install -e . --no-deps
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p test_independent_math_audit.py -v
python -m unittest discover -s tests -p test_velocity.py -v
git diff --check
```

With the authorized sibling Master-Thesis checkout at 059f00b and December 11 build/main.pdf, use `python tools/check_thesis_spec.py`. A mismatch requires source review. Do not rewrite fingerprints.

## Read-only private checks

The [Phase A protocol](../pso-effectiveness-phase-a/training_validation_protocol.md), [base configurations](../../configs/experiments/), [input rules](../../data/readme.md) and [pinned historical receipts](../../configs/experiments/partial_random_panel.json) identify local-only prerequisites. They include preserved inputs, training indices and authorized private outputs/pso-effectiveness-phase-a and outputs/partial-random-mnb including NPZ and work receipts. The second command additionally requires outputs/velocity and the measured environment with matching code bytes and line endings. Use normal Python without -O.

```powershell
python -m tools.audit_partial_evidence
python -m tools.verify_velocity_receipts
```

The second command checks source, settings, schedule, implementation, environment, paired layout and SHA-256 for every saved completion and group. It reaggregates into temporary storage and compares seven CSV files and the JSON manifest. It never runs training. Hardware changes can fail the exact-identity gate. The public workbook check remains independent of this gate.

## Original numerical commands and recovery

These are for authorized reproduction in an isolated checkout with the original inputs and historical receipts. **The published panel is complete.** No numerical rerun is needed for reporting. The experiment code was frozen at 63cc2ab1450ac936d0eb0df1401f250e9719868f. Later commits add downstream tools and documentation. The runner resolves the most recent Git change to its tracked implementation paths, which must still identify 63cc2ab. Check the recorded file hashes before mixing receipts.

```powershell
python -m scripts.run_velocity smoke
python -m scripts.run_velocity panel
```

The first command produces two real V06 cases. Verify bounds, counter sums, seeds, 300 evaluations and completion before the full panel. To execute or resume one configuration in a reproduction checkout, use `python -m scripts.run_velocity panel --config V05`. This is an optional subset command, outside the recorded execution order. To resume the full original schedule after an ordinary interruption, repeat `python -m scripts.run_velocity panel`. Phase B locks the directory, checks identities and skips completed jobs. It reuses valid whole-swarm receipts. A partial swarm must start over. Features are recomputed deterministically at process restart. Preserve incompatible receipts separately. Do not edit checksums or the ledger. The historical guard uses the frozen original allowance. A hard kill can leave uncharged wall time. The later continuation did not require any additional numerical work.

To export a complete original-format panel in the isolated checkout use `python -m tools.export_velocity`. This writes the derived CSVs and manifest. It is specific to the recorded Windows CPU, complete coverage, no resumed timing and original budget. Review hardware metadata and treatment of interruptions before reporting a different run. New timings and hashes will differ. For the released evidence prefer the read-only commands above.
