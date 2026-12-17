# CLAUDE.md — engkit 工程工具共用核心函式庫與統一 CLI 整併規則

本檔給 Claude Code 在新 repo `engkit`（整併 `rita112025-cpu` 名下四個 Python 工具的共用核心）工作時讀取。動手前先讀 `README.md`、`docs/TOOL_INVENTORY.md`、`docs/MIGRATION_STATUS.md` 與 `src/engkit/` 實際內容。

## 1. 專案本質

把四個工程工具（`dwg_batch_tool`、`MEP_tray`、`scada-rack-dynamo`、`revit-crosscheck`）重複實作的底層能力，抽成一個內部共用套件 `engkit`，並提供一支統一 CLI；各工具改為依賴 engkit，行為保持不變。

- 四個工具的來源特性：
  - `dwg_batch_tool`：DWG→DXF 批次轉檔（accoreconsole）、ezdxf 解析、SQLite 證據式比對、tkinter GUI；325 collected pytest；有嚴格凍結與安全規則（唯讀 DWG、SHA-256、禁 ODA/COM/外部 API/OCR）。
  - `MEP_tray`：Python 核心 3D 正交路徑規劃、避障、規範檢查；DXF/DWG 與 Revit 外掛匯出。
  - `scada-rack-dynamo`：CSV 機櫃資料驗證（`validate_racks.py`）、Excel 清冊與 HTML 儀表板（`report_racks.py`）、Dynamo 內嵌程式（`scada_racks.py`）；79 個 unittest。
  - `revit-crosscheck`：Revit 交叉檢查工具（內部結構待清點，以「待補」標記直到讀取原碼）。
- 這是**抽取與行為保持**的工作：搬移邏輯不改語意；行為差異先記錄確認，不夾帶修正。

## 2. 目標架構

```
engkit/
  src/engkit/
    config.py        # 設定檔載入（JSON）、範本預設、機敏欄位不回寫
    paths.py         # 路徑解析：相對路徑以專案根為基準、中文/空白路徑、輸出樹排除、長路徑
    hashing.py       # SHA-256、轉檔前後完整性比對、檔案索引紀錄
    logs.py          # errors.log 行格式 [時間] 訊息、四欄位格式產生器、主控台解碼與輸出
    exporters.py     # CSV/JSON/HTML 報表輸出（含空資料仍寫表頭、覆寫失敗保留舊版）
    geometry.py      # 不建立（D-15）：四工具無共用幾何運算，幾何留在各工具
    validators.py    # 資料驗證：缺欄、重複 key、非有限數值、exit code 語意
    cli.py           # 統一 CLI（argparse 子命令，轉發工具原腳本；D-16）
    compat.py        # 舊工具相容層：舊函式名轉發新實作（遷移期）
  tools/
    dwg_batch_tool/  # 各工具移入後的歸屬（原測試套件隨行）
    mep_tray/
    scada_rack_dynamo/
    revit_crosscheck/
  tests/
    engkit/          # engkit 自身單元測試
    parity/          # 新舊實作對照測試（golden files）
  pyproject.toml
```

## 3. engkit 模組行為契約（搬移自四工具的既有行為，數值與語意逐字保留）

- `config.py`：`config.json` 不進版本控制；範本 `config.example.json` 的預設（空字串路徑、`input_dir`）照舊，`output_dir` 自 D-18 起為相對路徑 `output`（工具根目錄下、已 gitignore）；找不到必填路徑時以明確錯誤停止，不自動猜測（對應 dwg_batch_tool 的 `env_check` exit 3 語意）。
- `paths.py`：相對路徑以專案根為基準；輸出目錄位於輸入目錄內時自動排除輸出樹；中文與空白路徑的 ASCII 暫存檔名策略（優先 `output\logs\tmp`，其次 8.3 短路徑、`%TEMP%`、`C:\Users\Public`）；長路徑、鎖定、無寫入權限的錯誤可追蹤（處理存在、真實案例未測的事實保留）。
- `hashing.py`：SHA-256 計算與「轉檔前後比對」流程；檔案索引含 SHA-256 與 UTC 時間；**來源檔唯讀承諾**：任何 engkit API 不得開啟來源檔寫入。
- `logs.py`：`errors.log` 每行 `[本機時間到秒] 訊息`；四欄位（file、stage、exception type、message）由 `format_error` 產生，目前只有 dwg pipeline 使用，其他呼叫點維持各自的訊息格式、不強制統一（2026-12-17 決策 D-19）；單一項目失敗記錄後繼續批次；GUI/CLI 分別由呼叫端決定呈現。
- `exporters.py`：CSV 逐列寫、標準 CSV 無資料仍輸出表頭；覆寫單一檔案失敗時保留舊版。Excel 需要 openpyxl，缺少時仍產生其他輸出，**訊息由各工具沿用原行為**：scada-rack-dynamo 的 `report_racks.py` 印「保留舊檔：未安裝 openpyxl（不會自動安裝）」，dwg_batch_tool 記 `SKIPPED_DEPENDENCY`（2026-12-11 決策 D-11）。HTML 各工具版型不同，不統一樣板（SEMANTIC_DIFFS E-5）。
- `geometry.py`：**不建立**（2026-12-17 決策 D-15）。MEP_tray 的盒運算只有 MEP 使用，且搬出會讓 manifest `engine.code_sha256` 漏算影響結果的程式；scada 的偏移／旋轉直接呼叫 Revit API、只在 Dynamo 執行。幾何留在各工具；原則仍是**不做單位換算、不從名稱猜數值**（各工具自身的公尺↔mm、mm↔英尺換算維持原狀）。
- `validators.py`：缺欄/缺編號/重複編號/非有限數字為「錯誤」（exit 1）；備註待確認、關鍵字未命中、找不到模型為「警告」（不影響 exit）；對應 scada-rack-dynamo `validate_racks.py` 的分類。
- `cli.py`：`engkit validate <tool> <input>`、`engkit report <tool> <input> [--out DIR]`、`engkit hash <files...>`、`engkit env-check <tool>`；每個子命令 exit code 語意：0 成功、1 資料錯誤、3 環境缺失；用法錯誤 2（argparse 慣例）；轉發子命令一律回傳工具自身的 exit code（D-16）。

## 4. 凍結與紅線（繼承自各工具，遷移期間不得違反）

1. **dwg_batch_tool 凍結**：Retrieval/RAG、Ollama、Dify、Open WebUI、production automation、新 parser 仍凍結；engkit 抽取不得順手恢復或接線這些模組；核准狀態文字（NOT APPROVED）不得更動。
2. **來源唯讀**：DWG 與任何來源檔不得被 engkit API 寫入；SHA-256 前後比對流程保留。
3. **固定語意詞彙**（dwg_batch_tool）：`match_basis` 八類、`compliance_status` 四態、`evidence_level`、`SKIPPED_DEPENDENCY`、`OCR_REQUIRED`、`MATCH_UNCERTAIN` 等，engkit 不得新增同義狀態值或改寫字串。
4. **單位與推論**：尺寸單位沿用來源（mm / IFC 專案單位）；不換算、不推測、不合成句子冒充原文。
5. **依賴策略**：核心依賴只有標準庫 + `ezdxf` / `openpyxl` / `pandas` / `PyMuPDF` / `python-docx` 等既有套件；選用依賴（`ifcopenshell`、`pdfplumber`）保持選用，缺套件走 `SKIPPED_DEPENDENCY` 而非崩潰；engkit 本身不新增第三方依賴。
6. 不使用 ODA、COM/ActiveX、外部 API、OCR（適用四個工具，含 MEP_tray；決策 D-14）。MEP_tray 既有的 ODA File Converter 轉 DWG 留在原工具、不進 engkit。

## 5. 開發指令

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -e .[dev]
.venv\Scripts\python -m pytest tests\engkit -q
.venv\Scripts\python -m pytest tests\engkit tests\parity -q
.venv\Scripts\python -m pytest tools\dwg_batch_tool\tests -q        # 遷移後仍要全綠
python -m unittest discover -s tools\scada_rack_dynamo\tests -v     # 原測試語意保留
.venv\Scripts\engkit validate scada-racks SCADA_Racks_SoW_V6.csv
.venv\Scripts\engkit env-check dwg-batch-tool
```

## 6. 遷移程序（每個橫切模組 × 每支工具的固定流程）

1. **盤點**：讀原工具的對應實作，列出所有呼叫點與行為細節（含錯誤訊息字串）。
2. **golden files**：先在原工具產生輸出快照（CSV/JSON/報表/exit code），存入 `tests/parity/golden/<tool>/`。
3. **engkit 實作**：以型別註解＋docstring 實作模組，附 engkit 單元測試（先寫測試）。
4. **切換**：原工具改呼叫 engkit（過渡期經 `compat.py` 轉發，保留舊函式名）。
5. **parity 驗證**：重跑原工具，輸出與 golden files 逐欄逐值比對；差異即停即修。
6. **commit**：`feat(engkit):`、`refactor(<tool>):`、`test(parity):` 分開；一個模組×一個工具一組 commit。

## 7. 工作規範

- Python 3.10+；型別註解全覆蓋；public API 有 docstring（參數、回傳、例外、exit code）。
- `tsc` 對應物是 `mypy --strict`（或 pyright，擇一記錄於 DECISIONS）；每階段結束零錯誤。
- 測試框架：沿用各工具現況（pytest 為主、scada-rack-dynamo 為 unittest），engkit 自身用 pytest；不強制統一原工具框架。
- commit 前綴：`feat(engkit):`、`refactor(<tool>):`、`test(parity):`、`docs:`、`fix(<tool>):`；行為修正永不與搬移同 commit。
- 發現工具間同名函式語意不同（例如 hashing 比對時機、錯誤欄位命名差異）時：engkit 取交集行為，差異處以參數顯式化，並在 `docs/SEMANTIC_DIFFS.md` 記錄。
- UI 文字、註解、文件維持繁體中文。

## 8. 完成前檢查清單（每模組 × 每工具遷移後）

1. `pytest tests\engkit tests\parity -q` 全綠。
2. 該工具原有測試套件全綠（pytest 或 unittest 原框架）。
3. golden files 對照零差異；CLI 子命令 exit code 正確。
4. `mypy --strict`（或 pyright）零錯誤。
5. `docs/MIGRATION_STATUS.md` 更新：對照表（原函式 → engkit API）、語意差異決策、遺留項。
6. 回報含：測試數、parity 結果、決策、遺留項、下一模組建議。
