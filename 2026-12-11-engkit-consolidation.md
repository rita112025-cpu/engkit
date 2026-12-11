# engkit 工程工具共用核心整併實施計畫（Claude Code 執行版）

> **給 Claude Code：** 逐 Task 依序執行；每個「橫切模組 × 工具」組合遵守 CLAUDE.md 第 6 節固定流程（盤點 → golden files → engkit 實作 → 切換 → parity → commit）。全程行為保持，行為差異先記錄再確認。

**Goal:** 建立 `engkit` 共用套件（config / paths / hashing / logs / exporters / geometry / validators / cli），把 `dwg_batch_tool`、`MEP_tray`、`scada-rack-dynamo`、`revit-crosscheck` 四工具重複的底層能力抽成一處，提供統一 CLI，並以 golden files 對照保證行為不變。

**Architecture:** 先建立單測試環境與四工具清點（S0–S1），實作最低風險的三個橫切模組（hashing、logs、config，S2），隨後 paths、exporters、validators（S3–S5），最後 geometry 與統一 CLI（S6–S7）；工具遷移穿插在各模組落地後立即進行（先 scada-rack-dynamo 與 dwg_batch_tool 的非 AutoCAD 路徑，再 MEP_tray、revit-crosscheck），文件與終驗收尾（S8）。

**Tech Stack:** Python 3.10+、pytest、mypy --strict（或 pyright）、argparse、pyproject.toml（`-e .[dev]` 可編輯安裝）；沿用各工具原測試框架；選用依賴 ifcopenshell / pdfplumber 維持選用。

---

## 使用方式

1. 新建 repo `engkit`，將 `engkit-CLAUDE.md` 改名 `CLAUDE.md` 放根目錄。
2. 四個原工具 repo 以 clone 或複製方式放進工作區（對應 `tools/` 資料夾）；原碼不在時，prompt 中「讀取原工具」的步驟以我提供的檔案為準，缺的標「待補」。
3. Claude Code 啟動後先貼 S0；每完成一 Task 並 commit 後再貼下一個，一次一個。
4. 換新對話視窗開頭貼：「讀取 `CLAUDE.md`、`docs/TOOL_INVENTORY.md`、`docs/MIGRATION_STATUS.md`、`docs/SEMANTIC_DIFFS.md` 與 `docs/DECISIONS.md`，回報進度與下一個未完成 Task，繼續。」
5. 每完成兩個橫切模組穿插一次純 review：「對已遷移的 parity 測試與 engkit API 做 code review：重複碼、契約偏差、語意差異處理，逐條建議但先不改。」

### Token 消耗機制標示

- **[讀]** 反覆讀四工具原始碼找重複邏輯與語意差異（本計畫最大 input 來源）
- **[寫]** engkit 模組、golden files、parity 測試、文件
- **[迴圈]** golden 對照失敗 → 差異定位 → 修正 → 重跑；四工具測試套件輪流紅綠

---

## Task S0：四工具清點與 golden files 機制 [讀]

**Files：**
- Create：`docs/TOOL_INVENTORY.md`、`docs/DECISIONS.md`、`tests/parity/`（機制骨架）

**步驟：**
1. 逐工具記錄：檔案清單、測試框架與現行測試數、橫切能力分布（config/路徑/雜湊/日誌/匯出/幾何/驗證各由哪些函式承擔）、依賴清單。
2. 記錄不可變紅線：dwg_batch_tool 凍結清單與固定語意詞彙、scada-rack-dynamo 的 exit code 語意與報表行為、MEP_tray 的匯出格式承諾。
3. 建立 golden files 機制：pytest fixture 收集指定輸入的輸出快照（CSV/JSON/報表/exit code），提供 `assert_matches_golden()` 斷言工具；本 Task 先以 scada-rack-dynamo 的 `validate_racks.py`（僅讀 CSV，不需 Revit）產生第一組 golden。
4. 決策記錄：mypy vs pyright、工具納入方式（clone / 複製）、revit-crosscheck 待補清單。

**貼上提示詞：**

```
閱讀 CLAUDE.md。本 Task 唯讀＋建機制，不改任何原工具程式。
1. 盤點四個工具（tools/ 下；缺的標「待補」）：檔案清單、測試框架與數量、
   橫切能力分布（config/路徑/雜湊/日誌/匯出/幾何/驗證 的函式位置）、依賴；
2. 記錄不可變紅線清單（凍結模組、固定詞彙、exit code 語意、匯出承諾）入 docs/TOOL_INVENTORY.md；
3. 建立 tests/parity 機制：golden files 收集 fixture + assert_matches_golden() 斷言工具；
4. 以 scada-rack-dynamo 的 validate_racks.py 產生第一組 golden（含 exit code 與錯誤/警告全文）；
5. 決策記錄入 docs/DECISIONS.md（mypy/pyright、工具納入方式、revit-crosscheck 待補項）。
完成後回報清點摘要、第一組 golden 的內容摘要、全部待補項。
```

---

## Task S1：套件骨架與開發環境 [寫]

**Files：**
- Create：`pyproject.toml`、`src/engkit/__init__.py`、`tests/engkit/conftest.py`、`.gitignore`（含 `config.json`）、`README.md`（初稿）

**步驟：**
1. `pyproject.toml`：套件名 engkit、Python 3.10+、extras `dev`（pytest、mypy）與選用 extras 對齊原工具；`-e .[dev]` 可編輯安裝。
2. 型別檢查腳本 `npm` 對應物：`python -m mypy src --strict`（或 pyright）。
3. `tests/engkit/conftest.py`：暫存目錄 fixture（專案內 `.pytest_tmp`，沿用 dwg_batch_tool 慣例，避免 `%TEMP%` 權限問題）。
4. 驗證：`pytest tests/engkit -q`（空套件可跑）、`mypy src --strict` 零錯。

**驗證指令：** `pytest tests/engkit -q`；`python -m mypy src --strict`。
**Commit：** `chore: scaffold engkit package with pyproject and strict typing`

**貼上提示詞：**

```
依 CLAUDE.md 第 2、5 節建立 engkit 套件骨架：
1. pyproject.toml（Python 3.10+、dev extras、可編輯安裝驗證通過）；
2. 型別檢查依 DECISIONS 選定 mypy --strict 或 pyright，並驗證零錯誤；
3. conftest.py 提供 .pytest_tmp 專案內暫存 fixture（不用 %TEMP%）；
4. .gitignore 排除 config.json 與輸出/報表目錄；
5. README 初稿：定位、四工具清單、開發指令。
本 Task 不搬任何邏輯。回報安裝與檢查結果。
```

---

## Task S2：hashing + logs + config 三模組（最低風險先行）[讀＋寫＋迴圈]

**Files：**
- Create：`src/engkit/hashing.py`、`src/engkit/logs.py`、`src/engkit/config.py`、對應單元測試
- Modify：`tools/scada_rack_dynamo/`（第一支切換工具）、`tests/parity/golden/scada_rack_dynamo/`

**步驟：**
1. 盤點四工具的雜湊、日誌、設定讀取實作，記錄語意差異（例如：SHA-256 比對時機、errors.log 欄位差異、config 找不到路徑時的行為）入 `docs/SEMANTIC_DIFFS.md`。
2. 先寫 engkit 單元測試（sha256 穩定性、UTF-16 stdout 解碼後紀錄、config 範本預設與缺失路徑 exit 3 語意），再實作。
3. 切換 scada-rack-dynamo：`validate_racks.py` 與 `report_racks.py` 的設定與日誌部分改呼叫 engkit（經 `compat.py` 轉發，原函式名保留）。
4. parity：重跑 `validate_racks.py` 與 `report_racks.py`，輸出與 golden 逐值比對；`python -m unittest discover -s tests -v` 79 個測試維持通過。
5. dwg_batch_tool 的 config 讀取先行比對（不切換，僅記錄差異），因 GUI/config 邏輯複雜留到後續。

**驗證指令：** `pytest tests\engkit tests\parity -q`；`python -m unittest discover -s tools\scada_rack_dynamo\tests -v`。
**Commit：** `feat(engkit): add hashing, logging and config modules`、`refactor(scada-rack-dynamo): switch config/logging to engkit via compat`、`test(parity): golden snapshot for scada rack reports`

**貼上提示詞：**

```
依 CLAUDE.md 第 3、6 節實作 hashing、logs、config 三模組並切換第一支工具：
1. 先盤點四工具對應實作，語意差異（雜湊時機、日誌欄位、config 缺路徑行為）記入 docs/SEMANTIC_DIFFS.md；
2. TDD：engkit 單元測試先寫（SHA-256 前後比對流程、errors.log 四欄位、
   config 範本預設與 env_check exit 3 語意、UTF-16 accoreconsole 輸出解碼紀錄）；
3. 實作後切換 scada-rack-dynamo 的設定與日誌（compat.py 轉發，原函式名保留）；
4. 重跑 validate_racks.py 與 report_racks.py，輸出對 golden 逐值比對零差異；
   unittest 79 個測試維持通過；
5. dwg_batch_tool 的 config 僅比對記錄、不切換。
紅線：來源檔唯讀；不新增第三方依賴。回報測試數、parity 結果、語意差異決策。
```

---

## Task S3：paths 模組（最難的橫切面）[讀＋寫＋迴圈]

**Files：**
- Create：`src/engkit/paths.py`、單元測試
- Modify：`tools/dwg_batch_tool/` 的路徑處理（非 GUI 部分）、`tests/parity/golden/dwg_batch_tool/`

**步驟：**
1. 盤點：dwg_batch_tool 的輸入/輸出解析、輸出樹排除、ASCII 暫存檔名策略（優先序與 8.3 短路徑回退）；scada-rack-dynamo 的 CSV 相對模型路徑；MEP_tray 的匯出路徑。
2. engkit 測試先行：相對路徑以專案根為基準；輸出在輸入內時排除輸出樹；中文/空白路徑經 ASCII 暫存後改名；長路徑與無寫入權限的錯誤可追蹤（以模擬條件，不用真實公司檔）。
3. 切換 dwg_batch_tool 的非 GUI 路徑邏輯（GUI 呼叫點不動，經 compat 保持介面）；產生 golden：`scripts/pipeline.py` 對合成資料夾的輸出快照。
4. parity：`pytest tools/dwg_batch_tool/tests -q` 維持原基線（無 AutoCAD 環境約 301 passed / 24 skipped，skip 僅 accore 與缺選用套件）。

**驗證指令：** `pytest tests\engkit tests\parity -q`；`pytest tools\dwg_batch_tool\tests -q`。
**Commit：** `feat(engkit): add paths module with tmp-name and output-tree rules`、`refactor(dwg-batch-tool): route non-GUI path handling through engkit`

**貼上提示詞：**

```
依 CLAUDE.md 第 3、6 節實作 paths 模組並切換 dwg_batch_tool 非 GUI 部分：
1. 盤點三支工具的路徑處理差異入 SEMANTIC_DIFFS；
2. TDD：相對路徑基準、輸出樹排除、ASCII 暫存檔名（優先序：output\logs\tmp →
   8.3 短路徑 → %TEMP%\dwg_batch_tool → C:\Users\Public）、長路徑/鎖定/無權限錯誤追蹤（模擬條件）；
3. 切換 dwg_batch_tool 非 GUI 路徑邏輯（compat 轉發），GUI 呼叫點不改；
4. golden：pipeline.py 對合成資料夾的輸出快照，parity 零差異；
5. 原測試套件維持基線（約 301 passed / 24 skipped），skip 原因僅限 accore 與缺選用套件。
紅線：DWG 唯讀、SHA-256 前後比對保留、不動凍結模組。回報測試數與 parity 結果。
```

---

## Task S4：exporters 模組 [讀＋寫＋迴圈]

**Files：**
- Create：`src/engkit/exporters.py`、單元測試
- Modify：`tools/scada_rack_dynamo/report_racks.py`、`tools/dwg_batch_tool/` 匯出呼叫點、`tests/parity/golden/`（報表類 golden 擴充）

**步驟：**
1. 盤點：CSV/JSON 逐列寫、空資料仍輸出表頭、HTML 報表樣板（scada 儀表板、dwg 的 layer_check_report.html 等）、Excel 需 openpyxl 缺套件時 `SKIPPED_DEPENDENCY` 並回傳失敗狀態仍產生 HTML、覆寫失敗保留舊版。
2. engkit 測試先行：表頭行為、覆寫失敗保留舊版、缺 openpyxl 路徑（import 模擬）、HTML 樣板參數化。
3. 切換兩支工具的匯出呼叫；golden 擴充：兩工具的報表輸出快照（Excel 用值比對不比二進位）。
4. parity 兩工具測試套件全綠。

**驗證指令：** `pytest tests\engkit tests\parity -q`；`python -m unittest discover -s tools\scada_rack_dynamo\tests -v`；`pytest tools\dwg_batch_tool\tests -q`。
**Commit：** `feat(engkit): add exporters with header and overwrite semantics`、`refactor(scada-rack-dynamo,dwg-batch-tool): route report exports through engkit`

**貼上提示詞：**

```
依 CLAUDE.md 第 3、6 節實作 exporters 並切換兩支工具的匯出：
1. 盤點四工具的 CSV/JSON/HTML/Excel 輸出實作與差異，入 SEMANTIC_DIFFS；
2. TDD：空資料寫表頭、覆寫失敗保留舊版、缺 openpyxl → SKIPPED_DEPENDENCY 且仍產生 HTML、
   HTML 樣板參數化（儀表板、layer_check 兩種版型）；
3. 切換 report_racks.py 與 dwg_batch_tool 匯出呼叫（compat 轉發）；
4. golden 擴充：報表快照（Excel 比對儲存格值而非二進位），parity 零差異；
5. 兩工具測試套件維持全綠。
回報匯出語意對照表與 parity 結果。
```

---

## Task S5：validators 模組 [讀＋寫＋迴圈]

**Files：**
- Create：`src/engkit/validators.py`、單元測試
- Modify：`tools/scada_rack_dynamo/validate_racks.py`、`tools/dwg_batch_tool/` 的 BOQ/CAD 資料檢查呼叫點

**步驟：**
1. 盤點：scada 驗證分類（缺欄/缺編號/重複編號/非有限數字=錯誤 exit 1；備註待確認/關鍵字未命中/找不到模型=警告）；dwg 的資料檢查與 `MATCH_UNCERTAIN` 等狀態。
2. engkit 測試先行：錯誤/警告分類、exit code、聚合報告格式與 golden 一致。
3. 切換 `validate_racks.py` 與 dwg 的資料檢查；**固定語意詞彙逐字保留**（`MATCH_UNCERTAIN` 等不得改寫）。
4. parity：兩工具 golden 與測試套件全綠；MEP_tray 的規範檢查先盤點不切換（記錄為 S6 前置）。

**驗證指令：** `pytest tests\engkit tests\parity -q`；`python -m unittest discover -s tools\scada_rack_dynamo\tests -v`。
**Commit：** `feat(engkit): add validators with error/warning taxonomy`、`refactor(scada-rack-dynamo): switch validate_racks to engkit`

**貼上提示詞：**

```
依 CLAUDE.md 第 3、7 節實作 validators 並切換：
1. 盤點 scada 驗證分類與 dwg 資料檢查狀態值，差異入 SEMANTIC_DIFFS；
2. TDD：錯誤（exit 1）與警告（不影響 exit）分類、聚合報告格式對 golden、
   dwg 固定詞彙（MATCH_UNCERTAIN、INSUFFICIENT_EVIDENCE 等）逐字保留的斷言；
3. 切換 validate_racks.py 與 dwg 資料檢查呼叫點（compat 轉發）；
4. MEPT_tray 規範檢查僅盤點記錄，不切換；
5. golden 與原測試套件全綠。
回報分類對照表、測試數、parity 結果。
```

---

## Task S6：geometry 模組與 MEP_tray 切換 [讀＋寫＋迴圈]

**Files：**
- Create：`src/engkit/geometry.py`、單元測試
- Modify：`tools/mep_tray/`（正交路徑與幾何工具）、`tools/scada_rack_dynamo/scada_racks.py`（偏移旋轉呼叫點）

**步驟：**
1. 盤點：MEP_tray 的 3D 正交路徑、避障、規範檢查中的幾何部分；scada 的偏移（mm，模型內部座標方向）、逆時針旋轉（以中心）、同房間並排邏輯。
2. engkit 測試先行：偏移/旋轉純函式（給定輸入輸出表）、正交路徑段工具、**不換算單位**的斷言。
3. 切換 MEP_tray 幾何部分（其路徑規劃核心若與 engkit 抽象不合，僅抽「公用幾何運算」，規劃演算法本身保留在原工具並記錄決策）。
4. parity：MEP_tray 匯出（DXF 樣本值比對）與 scada 報表 golden；兩工具測試維持。

**驗證指令：** `pytest tests\engkit tests\parity -q`；MEP_tray 既有測試指令。
**Commit：** `feat(engkit): add geometry primitives`、`refactor(mep-tray): extract shared geometry operations`、`refactor(scada-rack-dynamo): route offset/rotation through engkit`

**貼上提示詞：**

```
依 CLAUDE.md 第 3、6 節實作 geometry 並切換 MEP_tray 與 scada 的幾何呼叫：
1. 盤點兩工具幾何實作（偏移、旋轉、並排、正交路徑）入 SEMANTIC_DIFFS；
2. TDD：偏移/旋轉/並排純函式輸入輸出表、正交路徑段工具、不換算單位斷言；
3. 切換原則：只抽公用幾何運算；路徑規劃演算法（避障、規範）保留在 MEP_tray，
   若有共用點以參數顯式化並記錄決策；
4. scada 的 scada_racks.py 偏移/旋轉呼叫點同步切換（Dynamo 內嵌程式以 compat 模組對應，
   註明 .dyn 需重新貼入的維護事實）；
5. parity：DXF 樣本值比對與報表 golden 零差異；原測試套件全綠。
回報幾何 API 清單、決策、parity 結果。
```

---

## Task S7：統一 CLI [讀＋寫＋迴圈]

**Files：**
- Create：`src/engkit/cli.py`（子命令 validate / report / hash / env-check）、`tests/engkit/test_cli.py`
- Modify：各工具 README 的 CLI 段落（記錄新入口，原入口保留）

**步驟：**
1. 子命令語意依 CLAUDE.md 第 3 節：`engkit validate <tool> <input>`、`engkit report <tool> <input> [--out DIR]`、`engkit hash <files...>`、`engkit env-check <tool>`；exit code：0 成功、1 資料錯誤、3 環境缺失。
2. 測試先行：各子命令對 golden 輸入的輸出與 exit code；未知工具名錯誤訊息；`--force`（標示資料有錯誤的報表，退出碼仍 1）語意沿用 scada 原行為。
3. 各工具原 CLI 入口（如 `python validate_racks.py`）維持可用（轉發 engkit），README 加對照表。

**驗證指令：** `pytest tests\engkit -q`；`.venv\Scripts\engkit validate scada-racks SCADA_Racks_SoW_V6.csv`（exit code 對照 golden）。
**Commit：** `feat(engkit): unified CLI with validate/report/hash/env-check`

**貼上提示詞：**

```
依 CLAUDE.md 第 3 節實作統一 CLI：
1. TDD：四個子命令的輸出與 exit code（0/1/3）對 golden；--force 語意沿用
   （報表標示「資料有錯誤」、退出碼仍 1）；未知工具名錯誤訊息；
2. 各工具原入口轉發 engkit 並維持原行為；README 加入新舊指令對照表；
3. CLI 不得直接接觸凍結模組；env-check 對 dwg-batch-tool 的輸出與原 env_check.py 對齊。
回報子命令測試表與 exit code 對照。
```

---

## Task S8：revit-crosscheck 接入、文件與終驗 [讀＋寫]

**Files：**
- Modify：`tools/revit_crosscheck/`（依盤點結果）、`README.md`、`docs/MIGRATION_STATUS.md`、`docs/SEMANTIC_DIFFS.md`
- Create：`docs/FINAL_REVIEW.md`

**步驟：**
1. revit-crosscheck 盤點（若 S0 標待補，此時以實際原碼補齊）：適用橫切模組清單、不適用部分記錄。
2. 完成四工具 × 已落地模組的遷移對照表總表；隱藏/未遷移清單與理由。
3. 終驗全跑：engkit 單元＋parity＋四工具原測試套件＋CLI 子命令 exit code 對照＋mypy 零錯。
4. `FINAL_REVIEW.md`：各模組測試數、parity 結果、語意差異決策總表、依賴清單、遺留項、第 5 支工具接入 SOP。

**驗證指令：**
```bat
pytest tests\engkit tests\parity -q
pytest tools\dwg_batch_tool\tests -q
python -m unittest discover -s tools\scada_rack_dynamo\tests -v
python -m mypy src --strict
```
**Commit：** `docs: finalize engkit migration report and integration SOP`

**貼上提示詞：**

```
終驗收尾：
1. revit-crosscheck 盤點（原碼已提供時）：列出可套用 engkit 模組清單，套用可行者走標準遷移流程，
   不適用者記錄理由；原碼仍缺時在 FINAL_REVIEW 標記完整待補前置；
2. 總表：四工具 × 模組的遷移對照（原函式 → engkit API）、語意差異決策總表；
3. 終驗全跑：engkit + parity + 四工具原測試套件 + CLI exit code + mypy --strict 零錯，數字入文件；
4. docs/FINAL_REVIEW.md 含「第 5 支工具接入 SOP」；
5. 檢查 commit 歷史（搬移與修正分離）與無 config.json / 輸出誤提交。
回報最終測試矩陣、未遷移清單與可直接發布狀態。
```

---

## 固定回報格式（每 Task 結尾要求）

```
完成回報（Task Sx / 模組 <name> × 工具 <tool>）
- 變更檔案：新增／修改（相容層轉發點）
- 測試：engkit 新增 N；parity 新增 N；原工具套件結果（N passed / N skipped，原因）
- golden 對照：差異數（目標 0）；差異處理過程（若有）
- 語意差異決策（SEMANTIC_DIFFS 新增條目）
- 紅線確認：來源唯讀／凍結模組未動／固定詞彙逐字保留
- 遺留項與下一模組建議
- git commit：<短雜湊> <訊息>
```
