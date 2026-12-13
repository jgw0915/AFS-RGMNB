# GitHub publication and recovery

The [baseline](baseline_review.md) was d41077010e8a6be5d4755c91002f69657ec78f75 on main at both ends. Normal fast-forward pushes to [AFS-RGMNB](https://github.com/jgw0915/AFS-RGMNB) preserve the original release commits [Total](https://github.com/jgw0915/AFS-RGMNB/commit/8b6753b38026936bdc634dfd37d79a434139daf8) and [Partial](https://github.com/jgw0915/AFS-RGMNB/commit/0f87db8801cc80d3300cf6f8b7f7cf162eb2be76). Verified all eleven remote annotated tag objects and peeled commits against their local ancestors. No extra development branch existed. No branches or tags were retired or rewritten.

The deployment distribution [7c13a8a](https://github.com/jgw0915/AFS-RGMNB/commit/7c13a8ad684bd5f126ccde1a58e9c6ef70b7ee7f) includes [the CLI](https://github.com/jgw0915/AFS-RGMNB/blob/7c13a8ad684bd5f126ccde1a58e9c6ef70b7ee7f/scripts/run_scale_up.py), [manifest](https://github.com/jgw0915/AFS-RGMNB/blob/7c13a8ad684bd5f126ccde1a58e9c6ef70b7ee7f/reports/phase-c-progressive-scale-up/smoke/manifest.json) and [workbook](https://github.com/jgw0915/AFS-RGMNB/blob/7c13a8ad684bd5f126ccde1a58e9c6ef70b7ee7f/reports/phase-c-progressive-scale-up/smoke/AFS-RGMNB_Phase_C_規模擴增與Bagging比較實驗報告.xlsx). Use the [current guide](../../docs/deployment/LAB_SERVER_EXECUTION_GUIDE.md) to select the tested revision. [CI 49153040708](https://github.com/jgw0915/AFS-RGMNB/actions/runs/49153040708) passed both Python 3.10 jobs on ubuntu-latest and windows-2022. Earlier failures were an unquoted YAML scalar, a pending-case test that accessed private data and a cp1252 progress message. See [validation](implementation_validation.md).

A separate clone without private data passed the full suite, S1 full planning and workbook verification. GitHub tree and workbook blob checks during publication matched the local tracked objects and [recorded digest](excel_report_validation.md). No private packs, paths, row-level checkpoints, recovery materials or trained parameters are required for the published report.

This document records the implementation checkpoint. To verify a later documentation revision, run the following from main and compare the actual commit with its [Actions run](https://github.com/jgw0915/AFS-RGMNB/actions/workflows/python310.yml).

```powershell
git fetch origin
git status --short --branch
git rev-parse HEAD
git rev-parse origin/main
git branch -avv
git ls-remote --heads origin
git ls-remote --tags origin
git ls-tree -r origin/main -- reports/phase-c-progressive-scale-up docs/deployment scripts/progressive
```
