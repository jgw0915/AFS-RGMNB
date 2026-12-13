# Windows Server 2022 實驗室執行手冊

**SERVER_RUNTIME_VALIDATION_PENDING**。桌機已完成兩個資料集的先導驗證。第一次在共用主機操作請先取得使用時段，完成第 1 至 5 節後再決定是否擴大。實驗皆使用訓練側資料，無須 Codex、Excel、GPU 或雲端服務。下列 PowerShell 命令請分段執行，遇錯即停。所有輸出檔與匯入目錄請用新名稱。

## 1. 先確認主機與工具

目標為 Windows Server 2022 x64、Git for Windows、64 位元 CPython 3.10。舊紀錄為兩顆 Xeon Silver 4309Y，共 16 實體核心、32 邏輯處理器、64 GB RAM，當時僅約 4.63 GiB 可用。每次重看即時資源。預留至少 8 GiB 給排程與輸出，另留安裝空間。

```powershell
Get-Command py,python,git -ErrorAction SilentlyContinue
py -0p
py -3.10 -c "import sys,struct; print(sys.executable,sys.version); assert sys.version_info[:2]==(3,10) and struct.calcsize('P')==8"
git --version
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,BuildNumber,FreePhysicalMemory
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,LoadPercentage
Get-PSDrive -PSProvider FileSystem
```

FreePhysicalMemory 單位為 KiB。若只有 python.exe 而沒有 py，請用已確認的直譯器完整路徑搭配 PowerShell 呼叫運算子 &。若兩者皆無，依實驗室規定取得 3.10 x64 安裝程式，選擇只安裝於個人帳號，重新開啟 PowerShell。沒有 Git 時請先取得核准的 Git for Windows。未在共用主機實測安裝程式、網路或權限。

## 2. 建立可重現的版本與環境

使用一般帳號與短路徑。新安裝從個人目錄執行下列命令。請用完整 clone，保留 Git 歷程以識別數值程式版本。

```powershell
Set-Location $HOME
git clone https://github.com/jgw0915/AFS-RGMNB.git afsc
Set-Location afsc
git status -sb
git rev-parse HEAD
```

既有工作目錄可另選下列方式更新。在原目錄內確認分支是 main 且沒有待保存的修改，若已分歧請另建 clone，勿覆寫現有工作。執行中切勿更版。

```powershell
git status --short --branch
git fetch origin
if ((git branch --show-current) -ne 'main' -or (git status --porcelain)) { throw 'Review existing work first' }
git merge --ff-only origin/main
```

固定採用通過本次數值測試的版本。下面的 detached HEAD 只供執行，保留 main 與所有歷史。若要保留日後更新的 main 環境，可在獨立 clone 操作。執行版本已有測試、範例、工作簿與完整腳本，本手冊另保留在 GitHub 的 main。

```powershell
$rev = 'e3bbf62b3e7f9fb82233f7d25953de177e1bc0b5'
git switch --detach $rev
if ((git rev-parse HEAD) -ne $rev) { throw 'Wrong revision' }
py -3.10 -m venv .venv
$py = (Resolve-Path .venv\Scripts\python.exe).Path
& $py -m pip install --only-binary=:all: -r requirements-lab-server.txt -r requirements-phase-c-report.txt
& $py -m pip install --no-build-isolation --no-deps -e .
& $py -m pip check
& $py -c "import afs_rgmnb,numpy,scipy,sklearn,psutil,threadpoolctl,xlsxwriter,openpyxl; print(numpy.__version__,scipy.__version__,sklearn.__version__)"
& $py -m unittest discover -s tests -v
```

應看到 1.26.4、1.11.4、1.4.2 及 179 項測試通過。數值運算另用 psutil 7.2.2 與 threadpoolctl 3.6.0。報告及完整測試需要 XlsxWriter 3.2.5 和 openpyxl 3.1.5，純運算可略過報告套件。無須執行 Activate.ps1 或調降系統安全性。重開終端後回到專案根目錄重新指定 $py、$cfg、$cli。

### 無網路安裝

在有網路且同為 Windows x64 Python 3.10 的電腦準備 wheel。可在安裝專案前用下列流程取代連網安裝。若無法直接 clone，請透過核准管道轉移乾淨完整的程式 clone 或 Git bundle，在主機上用 git clone 從 bundle 建立工作目錄。不可攜帶權杖、私人工作目錄或無關歷史。

```powershell
py -3.10 -m pip download --only-binary=:all: --dest wheelhouse -r requirements-lab-server.txt -r requirements-phase-c-report.txt
git bundle create afsc-main.bundle refs/heads/main
```

將 wheelhouse 放在主機版專案根目錄，先建好 .venv 並指定 $py，再執行以下命令，接續 pip check、匯入與測試。桌機已驗證 wheel 下載及離線安裝，未實測主機搬移。

```powershell
& $py -m pip install --no-index --find-links wheelhouse -r requirements-lab-server.txt -r requirements-phase-c-report.txt
& $py -m pip install --no-index --no-build-isolation --no-deps -e .
```

## 3. 私有資料移轉

只需從桌機原專案的 **data/raw/phase-c/** 安全複製下列兩個已備妥的檔案到伺服器同名相對路徑。請限制檔案權限，勿加入 Git。每個包內含 CSR 次數矩陣、標籤、群組、原始訓練列索引、101 及 102 各三組分割索引，無需另傳歷史壓縮檔、模型、原始文件、序列或 Dtest。不得換成線上版本。

|檔案|訓練池列數|位元組|SHA-256|
|---|---:|---:|---|
|20news.npz|15,062|2,691,102|e3febc084fe52b838e7bda866fec8728e3b3df93840d44d0dacc97340c39f3c0|
|lsu.npz|5,729|6,572,879|0937ed12f380bd7e5373f49fffd2f341b52eb9cb4eaa680149873b3726187aca|

```powershell
New-Item -ItemType Directory -Force data/raw/phase-c | Out-Null
$cfg = 'configs/deployment/lab_server.local.json'
$cli = 'scripts/run_scale_up.py'
if (!(Test-Path $cfg)) { Copy-Item configs/deployment/lab_server.example.json $cfg }
Get-Content $cfg
```

完成傳輸後在專案根目錄執行下列命令。若放在其他磁碟，請先將 $cfg 檔案中的 inputs、output、scratch 改為絕對路徑，例如 `D:/研究 資料/lsu.npz`。相對路徑以專案為根。使用 UTF-8 JSON，不要將私人設定提交至 Git。

```powershell
$pins = Get-Content configs/deployment/phase_c_inputs.json -Raw | ConvertFrom-Json
$local = Get-Content $cfg -Encoding UTF8 -Raw | ConvertFrom-Json
foreach ($ds in '20news','lsu') {
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $local.inputs.$ds).Hash -ne $pins.$ds.sha256) { throw "Wrong pack $ds" }
}
& $py $cli preflight --config $cfg
```

預期 READY、partitions_checked 為 4，並列出 CPU、環境、可用 RAM、磁碟。preflight 不訓練，會檢查檔案與陣列指紋、分割列序、群組隔離、類別涵蓋、Dfit 詞彙指紋、寫入權限及鎖定。執行前會再次檢查。

## 4. 第一輪主機先導驗證

先測一個單元、種子 42。下例 S0 含兩資料集，S1 先跑 20News 一例，S5 再測兩資料集的慣性對照。plan 不會訓練。若中途任何命令失敗，請先看第 9 節。

```powershell
& $py $cli plan --config $cfg --stage S0 --profile screening --unit 101
& $py $cli run --config $cfg --stage S0 --profile screening --unit 101 --workers 1 --threads 1
& $py $cli verify --config $cfg --stage S0 --unit 101
& $py $cli run --config $cfg --stage S1 --dataset 20news --level m256 --unit 101
& $py $cli verify --config $cfg --stage S1 --dataset 20news --level m256 --unit 101
& $py $cli run --config $cfg --stage S5 --unit 101
& $py $cli verify --config $cfg --stage S5 --unit 101
& $py $cli report --config $cfg --stage S5 --unit 101 --destination outputs/first-s5
& $py tools/verify_phase_c_report.py outputs/first-s5
```

檢查各段 complete 數依序為 2、1、2，且無未完成或失敗。S0 只有基準及 P01。第 04 頁看基準，第 06 頁看配對差。核對 [桌機先導結果](../../reports/phase-c-progressive-scale-up/smoke/results.csv) 的分類正確率、評估次數及分割，記錄主機實際耗時和記憶體。若分類結果不同請先排查，勿直接擴增。

## 5. 執行各階段

screening 為 2 資料集 × 2 單元 × 1 種子，full 加入種子 43、44。預設 screening。先 plan 再選一個 stage 執行。以下命令逐行選用，不要整段一次送出。所有設定均可搭配 --dataset lsu 或 --dataset 20news、--unit 102 或 --level。相同案例在 full 會沿用已驗證的 screening。S0 至 S8 預設共 372 例，完整清單見 [排程](../../reports/phase-c-progressive-scale-up/experimental_schedule.csv)。

```powershell
& $py $cli run --config $cfg --stage S0 --profile full
& $py $cli plan --config $cfg --stage S1 --profile full --destination outputs/s1-plan.json
& $py $cli run --config $cfg --stage S1 --profile screening
& $py $cli run --config $cfg --stage S1 --profile full
& $py $cli run --config $cfg --stage S2 --profile screening
& $py $cli run --config $cfg --stage S3 --profile screening
& $py $cli run --config $cfg --stage S4 --profile screening
& $py $cli run --config $cfg --stage S5 --profile screening
& $py $cli run --config $cfg --stage S6 --profile screening
& $py $cli run --config $cfg --stage S7 --profile screening
& $py $cli run --config $cfg --stage S8 --profile screening
```

依序可用的 --level 範例如下。S0、S5 為 base，其他可用 m256、G10、L25、Tmax10、Np100、Imax25、moderate。完整層級見 [固定設計](../../configs/experiments/phase_c_progressive.json)。S7 各自獨立執行。S8 固定 reference、moderate、large、population、interaction 五組，執行前先檢閱並保存計畫。若要另行設定卡方袋裝比較組，先在 $cfg 修改 bag_reference 的 m、G 至清單允許值，以不同輸出目錄保存。預設 512 與 10，沒有自稱已調到最佳。

### 逐階段承接

省略 --selection 即固定參考設計。承接時先完成所選範圍並檢視正確率、建構時間、重新生成及記憶體。下例由操作者選 m256 示範，程式不依最高分自動選定。請保存原提案、任何調整理由及最終計畫。S1 必須從原始設定出發。S2 至 S7 的目標因子會依排程變動，其餘由 values 承接。S7 轉 S8 時需明確檢視 combined 的四個非參考組，各組覆蓋原始參考設定，沒有自動帶入 values。保留 reference 為空物件，不可重複組合。

```powershell
& $py $cli recommend --config $cfg --stage S1 --profile full --pick m256 --destination outputs/s2-choice.json
& $py $cli plan --config $cfg --stage S2 --profile screening --selection outputs/s2-choice.json --destination outputs/s2-plan.json
Get-FileHash outputs/s2-choice.json,outputs/s2-plan.json
& $py $cli run --config $cfg --stage S2 --profile screening --selection outputs/s2-choice.json --confirm
```

確認前請核對 parent_ids、evidence_sha 及設定。提案為人工選擇的紀錄，雜湊不能證明研究理由。後續查詢、驗證、續跑與匯出須使用同一份 --selection，續跑也要 --confirm。只要用 Dvalidation 選參數，該資料即屬調參資料，仍需另行驗證。

## 6. 監看、停止與復原

開第二個 PowerShell 視窗，回到相同專案及環境，帶入相同的選項。以下以預設 S1 full 為例。

```powershell
$py = (Resolve-Path .venv\Scripts\python.exe).Path
$cfg = 'configs/deployment/lab_server.local.json'
$cli = 'scripts/run_scale_up.py'
& $py $cli status --config $cfg --stage S1 --profile full
$log = Get-ChildItem outputs/phase-c-progressive/cases -Filter events.jsonl -Recurse | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($log) { Get-Content -LiteralPath $log.FullName -Tail 5 -Wait }
```

Ctrl+C 停止追蹤。status 的 planned、counts、locked、seconds 及逐例 step、member、checkpoint 可用來判斷進度。seconds 加總各案例已記錄秒數，多工時不同於牆鐘時間。running 且持鎖時請勿另啟同目錄工作。斷線後先查狀態，單有 .lock 檔不代表持鎖。事件紀錄位於 output/cases/識別碼前24字元/events.jsonl。

在執行視窗按一次 Ctrl+C，等待程序退出。重新連線後，若無持鎖程序，可用以下命令。run 與 resume 都會跳過相容的已完成案例，完整驗證失敗會傳回非零代碼。

```powershell
& $py $cli resume --config $cfg --stage S1 --profile full
& $py $cli verify --config $cfg --stage S1 --profile full
```

完成每個袋裝方法、特徵輪及整組成員比較才有可恢復檢查點。未完成的 swarm 重新計算該成員，沒有粒子中途恢復。若遠端桌面中斷，程序能否存活取決於登入工作階段與系統政策。關閉視窗或登出可能中止程序。需要長時間執行時先與管理者確認允許方式，勿假設會常駐。保留整個 output，不可刪除 shared 或手動改收據。失敗先排除原因，再用相同參數 resume。

## 7. 限制資源

預設 workers 與 threads 各 1，max_memory_mib 為 3072，min_free_mib 與 min_disk_mib 各 1024。max_seconds 為 null，沒有 30 分鐘限制。可用 --max-seconds 600 在安全邊界合作停止，長單一工作可能超過指定時間。每個案例與多個檢查點會重查資源。這是事前准入與運行中檢查，無法強制限制 OS 記憶體。請依 [估算表](../../reports/phase-c-progressive-scale-up/resource_estimation.md) 留額外空間。

穩定完成單工測試後，若主機允許，先將設定檔 workers 改為 2，仍用 threads 1，重新 preflight 及 plan，以 --workers 2 --threads 1 執行小範圍。workers 為上限。並行總執行緒不可超過實體核心數。數值函式庫另有限制，請勿同時啟動多個獨立排程來規避限制。更改 threads、程式或相依版本會改變環境識別，請用新 output。依共用主機負載保守調整，不可關閉他人的工作。

## 8. 安全匯出、帶回桌機與重建報告

先驗證再匯出。以下示範完整 S1。可分階段匯出其他檔案，但不要同時合入 screening 與包含該批的 full。未完整的範圍也可單獨匯出，status.csv 會列出未完成項目，報告只納入已驗證的完整案例。

```powershell
& $py $cli verify --config $cfg --stage S1 --profile full
& $py $cli export --config $cfg --stage S1 --profile full --destination outputs/server-s1.json
Get-FileHash outputs/server-s1.json -Algorithm SHA256
& $py $cli report --config $cfg --stage S1 --profile full --destination outputs/server-s1-report
& $py tools/verify_phase_c_report.py outputs/server-s1-report
```

只傳輸 server-s1.json，另保存外部 SHA-256 供比對。檔案包含匿名統計、設定、環境、雜湊、完成狀態與搜尋診斷。配對表及報告可由該檔案重建。避免傳輸 shared、cases、輸入資料或私人設定。在桌機同版本完整環境建立 outputs，將檔案置於下列位置後執行。import 只驗證與產生新資料夾，不會匯入本機計算快取，無需輸入資料。若檔案已存在請改新名稱。

```powershell
Get-FileHash outputs/server-s1.json -Algorithm SHA256
& $py $cli import --config configs/deployment/lab_server.example.json --package outputs/server-s1.json --destination outputs/verified-s1
& $py scripts/generate_phase_c_excel.py --packages outputs/server-s1.json --destination outputs/meeting-s1
& $py tools/verify_phase_c_report.py outputs/meeting-s1
```

可在 --packages 後以空白列出多個互不重複、設定相容的同批匯出檔。請分開不同主機、不同袋裝設定或不同計時範圍。數值結果見 results.csv，配對見 paired.csv、comparisons.csv，診斷見 diagnostics.csv、engineering.csv。人工發布時只在桌機將已審閱的 manifest.json、派生表及工作簿複製到 reports 下新的研究目錄，逐檔檢查私人資料、程式版本、樣本數、計時範圍與雜湊，明列檔名執行 git add、git diff --cached --stat、git diff --cached --check，審核與授權後再 commit、正常推送。伺服器不自動推送。

## 9. 排錯

|現象|處理|
|---|---|
|找不到 Python、版本或位元數錯誤|回到第 1 節。用實際 3.10 x64 重建新環境，勿沿用 3.12 的 .venv。|
|啟用被限制、中文路徑錯誤|直接呼叫 $py，使用短的使用者目錄、引號及 UTF-8 設定，可在目前視窗設定 $env:PYTHONUTF8='1'。|
|找不到 wheel 或匯入失敗|確認 Windows x64 與 3.10 的 wheelhouse，重新執行 pip check。請勿任意升級數值套件。|
|檔案不存在、指紋或分割錯誤|比對第 3 節兩檔的長度與摘要，重新傳輸。勿更改 pins 來通過檢查。|
|RAM 或磁碟不足|等待資源釋出，降低 workers，或在更充足的磁碟建立新一批實驗。不可刪除未完成收據。|
|程序崩潰或逾時|先查鎖與事件，確認沒有其他工作，再用同組參數 resume。|
|環境、檢查點不相容|保留原目錄，還原正確版本及執行緒設定或使用新目錄。檢查檔案是否損壞。|
|彙整不完整|用相同 profile、stage、level、unit、dataset 和 selection 查 status 與 verify。排除未完成案例，重新匯出新檔。缺值不能視作零。|
