# Reproduce Phase C

Use the current [Traditional Chinese deployment guide](../../docs/deployment/LAB_SERVER_EXECUTION_GUIDE.md) for the full installation, offline wheels, live admission, monitoring, all stage choices and return workflow. Run from the repository root in a complete clone. For the executable distribution use revision 7c13a8ad684bd5f126ccde1a58e9c6ef70b7ee7f. The numerical code digest is bound to 2d919cde5833229603247ba9040626306fef7f68. Documentation commits do not change it.

## Public reproduction without the private packs

Choose new output names if already present. These commands use a local, non-activated Windows environment.

```powershell
py -3.10 -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install --only-binary=:all: -r requirements-lab-server.txt -r requirements-phase-c-report.txt
& $py -m pip install --no-deps --no-build-isolation -e .
& $py -m unittest discover -s tests -v
& $py -m unittest discover -s tests -p test_independent_math_audit.py
$study = 'reports/phase-c-progressive-scale-up'
New-Item -ItemType Directory -Force outputs | Out-Null
& $py tools/verify_phase_c_report.py "$study/smoke"
& $py scripts/generate_phase_c_excel.py --packages "$study/smoke/manifest.json" --destination outputs/phase-c-rebuilt --local-smoke
& $py tools/verify_phase_c_report.py outputs/phase-c-rebuilt
& $py tools/plan_phase_c_resources.py --destination outputs/phase-c-plan.csv
& $py scripts/run_scale_up.py plan --stage S1 --profile full --config configs/deployment/lab_server.example.json
```

The generator produces CSVs and native charts from the integrity-checked export. Compare numerical values and case keys, allowing CSV newline conventions and regenerated workbook dates. The plan exports all 372 default cases via the resource tool. The CLI plan describes a selected stage and environment.

## Private checks and computation

Only the original desktop with the sibling thesis can run `python tools/check_thesis_spec.py`. The two verified server inputs already exist in data/raw/phase-c on the source desktop. If reconstructing them for forensic comparison, the original Phase A files, source archives, Phase B environment and preserved role definitions are required. Use the original desktop Python 3.12.7 environment and `python scripts/prepare_scale_inputs.py --destination outputs/repack-check`. Compare the regenerated pins.json to configs/deployment/phase_c_inputs.json. Stop on any mismatch, including serialization differences. The server uses the exact original packs.

To reproduce the six desktop cases in a fresh private output root, configure the template as in the guide. The numeric CLI defaults to screening. Each of the following stages is limited to unit 101. Verify all statuses before combining exports.

```powershell
$cfg = 'configs/deployment/lab_server.local.json'
$cli = 'scripts/run_scale_up.py'
& $py $cli preflight --config $cfg
& $py $cli run --config $cfg --stage S0 --unit 101
& $py $cli run --config $cfg --stage S1 --unit 101 --level m256
& $py $cli run --config $cfg --stage S5 --unit 101
& $py $cli verify --config $cfg --stage S0 --unit 101
& $py $cli verify --config $cfg --stage S1 --unit 101 --level m256
& $py $cli verify --config $cfg --stage S5 --unit 101
& $py $cli export --config $cfg --stage S0 --unit 101 --destination outputs/c2-0.json
& $py $cli export --config $cfg --stage S1 --unit 101 --level m256 --destination outputs/c2-1.json
& $py $cli export --config $cfg --stage S5 --unit 101 --destination outputs/c2-2.json
& $py scripts/generate_phase_c_excel.py --packages outputs/c2-0.json outputs/c2-1.json outputs/c2-2.json --destination outputs/c2-report --local-smoke
& $py tools/verify_phase_c_report.py outputs/c2-report
```

If the S1 run stops, check `& $py $cli status --config $cfg --stage S1 --unit 101 --level m256` then use `& $py $cli resume --config $cfg --stage S1 --unit 101 --level m256`. Do the same with the exact original selectors for any other stage. A changed environment requires a new root. Do not add local-smoke to actual server reports. Store original proposals and exports alongside their external SHA-256. Use only the sanitized copy for review.
