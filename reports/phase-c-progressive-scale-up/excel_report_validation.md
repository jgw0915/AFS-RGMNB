# Phase C report verification

[AFS-RGMNB_Phase_C_規模擴增與Bagging比較實驗報告.xlsx](smoke/AFS-RGMNB_Phase_C_規模擴增與Bagging比較實驗報告.xlsx) · 50,363 bytes · SHA-256 **81a2ec50a95db3fa15f05054b9d7ac99b9eada33f53f279b081e7fd2b44d076a**

[Sanitized input](smoke/manifest.json) binds six cases to numerical revision 2d919cde5833229603247ba9040626306fef7f68. [Exporter](../../scripts/phase_c_report.py) generates 60 method rows, 42 within-case pairs and six diagnostic rows. [XlsxWriter generator](../../scripts/generate_phase_c_excel.py) uses a local generation date and cached difference formulas. ZIP metadata and file hash can vary on regeneration. Compare values, eligibility and references.

|Sheets|Purpose|
|---|---|
|01_研究摘要, 02_實驗資料集, 03_實驗參數設定|Scope, paired benchmark comparisons, role fingerprints and plan|
|04_Bagging基準比較, 05_規模擴增結果, 06_方法配對比較|Primary classification accuracy, population SD, seconds, counts and paired deltas|
|07_PSO搜尋診斷, 08_運算效率|Supporting search and engineering measures|
|09_完整實驗紀錄, 10_研究結論與限制|Filterable measurements, provenance and unresolved interpretation|

[Independent openpyxl check](../../tools/verify_phase_c_report.py) performed 1,966 comparisons including accuracy, population SD, timing, eligibility, matched deltas, win counts, CSV rows and summary signs. Recalculation with desktop Microsoft Excel CalculateFullRebuild on a read-only original and separate saved copy agreed on all eight formulas for 1,974 checks. Two editable chart sources use the summary rows. ZIP integrity, no external links, no errors, freeze panes, filters and print areas checked. Native Excel PDF exports of all ten sheets were inspected visually, sampling the first page for the wide detailed log. Headers, chart placement, numeric formats and missing results were checked. No obvious overlap or broken references. This does not test pagination of future larger panels.

Partial-panel and resumed controls were also tested. Missing results do not create zero accuracy rows. The status CSV preserves pending cases. Numeric zero SD for one observation denotes a descriptive population value only.
