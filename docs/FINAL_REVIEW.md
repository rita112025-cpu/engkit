# engkit 整併終驗報告

日期：2026-12-17（Task S8）。範圍：計畫 `2026-12-11-engkit-consolidation.md` 的 S0～S8。

## 1. 結論

- engkit 已落地 6 個模組：`hashing`、`logs`、`config`、`paths`、`exporters`、`validators`，以及統一 CLI（`cli`、`__main__`）。另有遷移期的 `compat` 相容層。
- 實際切換到 engkit 的工具只有 **scada-rack-dynamo** 和 **dwg_batch_tool**。MEP_tray、revit-crosscheck 盤點後不切換，理由見第 4 節。
- 所有切換都有 golden 對照，零差異；四個工具的原測試套件結果與切換前相同。
- **可發布狀態**：程式碼可用。不過 `engkit.exe` 要重新執行 `pip install -e .` 才會產生；第 6 節的遺留項沒有一項會阻擋使用。

## 2. 最終測試矩陣（2026-12-17 實跑，engkit `.venv`，Python 3.12）

| 套件 | 結果 | 與基準比較 |
|---|---|---|
| `pytest tests\engkit tests\parity` | 139 passed（engkit 102、parity 37） | — |
| `mypy --strict`（`src/`） | 零錯誤，10 個檔 | — |
| dwg_batch_tool `pytest`（`tools/`） | 521 passed、26 skipped | 與 S0 基準相同；skip 都是 accoreconsole 未設定 |
| scada-rack-dynamo `unittest` | 85 ran，84 passed，1 failed | 與 S0 基準相同；失敗是既有的 DynamoSyncTest（`.dyn` 內嵌程式未同步） |
| MEP_tray `pytest`（`tools/`） | 821 passed、1 skipped、26 deselected | 與 S0 的 `tools/` 快照相同；deselected 是預設不跑的 autocad／revit／slow 標記 |
| revit-crosscheck `pytest`（`tools/`） | 34 passed | 與 S0 基準相同 |

dwg_batch_tool 在 S3、S4 也用原 venv（沒裝 engkit，經 `engkit_bootstrap` 找到 `src/`）跑過，結果相同。

### CLI exit code 對照（實跑）

| 指令 | exit |
|---|---|
| `python -m engkit validate scada-racks tools\scada_rack_dynamo\SCADA_Racks_SoW_V6.csv` | 0（只有警告） |
| `python -m engkit validate scada-racks tests\parity\inputs\scada_rack_dynamo\synthetic_errors.csv` | 1 |
| `python -m engkit hash pyproject.toml` | 0 |
| `python -m engkit hash nope.txt` | 1 |
| `python -m engkit validate nope x` | 2（未知工具） |
| `python -m engkit env-check scada-racks` | 2（不支援） |
| `engkit env-check dwg-batch-tool` | 與原 `env_check.py` 相同：本機沒有 accoreconsole，回 3（由 parity 測試在暫存副本中驗證） |

## 3. parity（golden）總表

| 工具 | golden 組數 | 內容 |
|---|---|---|
| scada-rack-dynamo | validate 7、report 9 | 正式 CSV、合成錯誤、空資料、缺欄、無法讀取、房間快取、數字邊界、缺 openpyxl、`--force`、舊 Excel 被鎖 |
| dwg_batch_tool | pipeline 4、convert precheck 1、exports 2 | 多格式管線、轉檔前檢查（不可寫、非 ANSI 路徑）、CSV／JSON／HTML 輸出（有 DXF／無 DXF） |
| revit-crosscheck | cli 2 | 範例比對（exit 1）、設定錯誤（exit 2）；只鎖定原行為（D-05） |
| 統一 CLI | 13 | 與工具原入口逐行等價（validate 7、report 5、env-check 1） |

所有 golden 都先從**原 repo（切換前）**產生，再用 `tools/`（切換後）比對。

## 4. 四工具 × 模組遷移總表

| 模組 | scada-rack-dynamo | dwg_batch_tool | MEP_tray | revit-crosscheck |
|---|---|---|---|---|
| hashing | 無對象 | ✅ `sha256`、`copy_hashed`、`engineering_data.digest` | 不切換：JSON 物件雜湊（H-5） | 無對象 |
| logs | ✅ `safe_console_output` | ✅ `log_error`、`decode_console`（訊息格式不統一，L-2） | 無對象 | 無對象 |
| config | 無對象（C-6，沒有設定檔） | ✅ `load_config`、`resolve` | 無對象 | 不切換：必填鍵檢查不屬 config |
| paths | 不切換：預設 CSV 路徑（P-8） | ✅ `short_path`、`is_script_safe`、`safe_tmpdir`、`is_ansi_representable`、`require_writable`、`ensure_output_outside_inputs`、`is_within` | 不切換：輸出沙箱（P-8） | 無對象 |
| exporters | ✅ `replace_atomically` | ✅ `write_csv`（4 處） | 無對象 | 不切換（D-17） |
| validators | ✅ `Issue`、`ERROR`／`WARNING`、`parse_finite`、`count_levels`、`exit_code`、`duplicate_key` | 不切換：證據分類（D-13） | 不切換：`Finding.status` | 不切換（D-17） |
| geometry | 不建立（D-15） | 不建立 | 不建立（D-15） | 不建立 |
| CLI | ✅ `validate`、`report` | ✅ `env-check` | 沒有 CLI | 不接入（D-17） |

逐函式的對照見 [MIGRATION_STATUS.md](MIGRATION_STATUS.md)。

## 5. 語意差異與決策總表

- 語意差異：[SEMANTIC_DIFFS.md](SEMANTIC_DIFFS.md) 共 51 條（H-1～7、L-1～6、C-1～8、P-1～8、E-1～7、V-1～6、G-1～5、CLI-1～4）。
- 決策：[DECISIONS.md](DECISIONS.md) D-01～D-17。其中跟計畫不同的有：
  - D-12：HTML 樣板不統一。
  - D-13：dwg 資料檢查不切換。
  - D-15：不建立 geometry。
  - D-16：CLI 轉發的方向與計畫相反。
  - D-17：revit-crosscheck 不切換。
- 經使用者確認的：D-02、D-11、D-14、D-15。
- 原則：所有差異都照原行為保留；修正行為的 commit 一個也沒有。

## 6. 遺留項

1. ~~dwg_batch_tool 的 hashing／logs／config 還沒切換~~：2026-12-17 已切換（計畫外追加），dwg 套件兩個 venv 都是 521 passed、26 skipped。
2. ~~errors.log 四欄位要不要統一~~：2026-12-17 決定維持現狀（D-19），CLAUDE.md 描述已改成符合現況。
3. ~~`float()` 接受底線與全形數字~~：2026-12-17 決定維持接受（D-19）。
4. ~~`tests/parity/sources.py` 會退回同層的原 repo~~：已移除；`ENGKIT_SRC_<TOOL>` 路徑錯誤時改為直接報錯（D-19）。
5. ~~dwg pipeline 的 golden 含 `python` 欄位~~：已移除，golden 從原 repo 重新產生，只少了這一行。
6. scada DynamoSyncTest 的既有失敗不在 engkit 範圍，2026-12-17 決定先不動（D-19）；處理時要在 Revit／Dynamo 實跑驗收。另外，`.dyn` 只要重新貼入內嵌程式，就要同步 `scada_racks.py`。
7. ~~dwg `config.example.json` 的 `output_dir` 指向 `D:/drawings/output`~~：2026-12-17 改為相對路徑 `output`（D-18，`fix(dwg-batch-tool)`）。
8. commit 前綴有 `dwg-batch-tool` 和 `dwg_batch_tool` 兩種寫法、`scada-rack-dynamo` 和 `scada_rack_dynamo` 兩種寫法；歷史不改寫，之後統一用連字號。
9. `engkit.exe` 要重新執行 `pip install -e .` 才會產生。

### commit 衛生（S8 檢查）

- 沒有提交 `config.json`、`output/`、`errors.log`、`environment_check.txt`、`.pytest_tmp` 或 `__pycache__`。
- 被追蹤的 `.xlsx` 只有兩個，都是工具原本就有的來源檔：`tools/dwg_batch_tool/demo_multiformat/old_boq.xlsx`、`tools/scada_rack_dynamo/機櫃規格與位置配置表.xlsx`。
- 沒有任何 commit 同時修改 `src/engkit/` 和 `tools/`；`fix(...)`（行為修正）commit 數為 0。

## 7. 紅線確認

- **來源唯讀**：engkit 沒有任何 API 以寫入模式開啟來源檔。`sha256_file`、`is_unchanged`、`copy_hashed` 對來源只用 `rb` 開檔（有測試），CLI `hash` 有唯讀檔測試。
- **凍結模組**：dwg 的 Retrieval／RAG、Ollama、Dify、Open WebUI 沒有被 import 或修改；CLI 用子行程執行，不 import 工具模組。
- **固定詞彙**：`SKIPPED_DEPENDENCY`、`MATCH_UNCERTAIN`、`INSUFFICIENT_EVIDENCE`、`match_basis`、`NOT APPROVED` 等全部逐字保留，engkit 裡沒有同義值。
- **ODA／COM／外部 API／OCR**：engkit 都沒有使用。MEP_tray 既有的 ODA 轉檔留在原工具，不進 engkit（D-14）。
- **依賴**：engkit `dependencies = []`，只用標準庫；工具依賴放在 extras，版本範圍沿用原工具。

## 8. 第 5 支工具接入 SOP

1. **匯入**：用 `git archive HEAD` 匯入到 `tools/<tool>/`，在 `SOURCE.md` 記錄來源 repo、commit 與日期（D-02）；不帶 venv、輸出、`config.json`。
2. **盤點**：在 `docs/TOOL_INVENTORY.md` 新增一節，記錄入口、測試框架與基線數字、依賴、`requires-python`、紅線、各橫切能力的原函式位置；跟 CLAUDE.md 契約不一致的地方先記錄，不修改。
3. **基線**：在 `tools/<tool>/` 跑原測試套件，把數字寫進 MIGRATION_STATUS 的「測試基線」。
4. **適用性判斷**：逐模組對照第 4 節的總表。只有在「語意相同、或能用參數顯式化差異」的情況下才切換。遇到下列任一情況就不切換，並寫成 D-xx：
   - 工具的 `requires-python` 比 engkit 低；
   - 執行環境沒有 engkit（例如 Dynamo、Revit）；
   - 工具有涵蓋原始碼的指紋機制；
   - 狀態值屬於固定詞彙。
5. **golden**：用 `ENGKIT_SRC_<TOOL>=<原 repo>` 從**原 repo**產生 `tests/parity/golden/<tool>/`；暫存路徑、時間、雜湊要正規化；golden 不得寫入 repo 外的任何地方。
6. **TDD**：engkit 缺的功能先寫 `tests/engkit/` 測試，再實作；`mypy --strict` 零錯誤。
7. **切換**：工具加 `engkit_bootstrap.py`，經 `engkit.compat` 保留舊函式名；只刪除被取代的定義，不改呼叫點。
8. **parity**：不設環境變數，以 `tools/` 重跑 golden，必須零差異；原測試套件也要和基線一致。
9. **CLI**：若工具有單一輸入檔的入口，就在 `engkit.cli.TOOLS` 加一筆對應，並在 `test_cli_forwarding.py` 加逐行等價測試。
10. **commit**：`test(parity):` → `feat(engkit):` → `refactor(<tool>):` → `docs:` 分開提交；行為修正一律用獨立的 `fix(<tool>):`，不和搬移放在同一個 commit。
11. **文件**：更新 SEMANTIC_DIFFS（新編號段）、DECISIONS、MIGRATION_STATUS、README 的 CLI 對照表。
