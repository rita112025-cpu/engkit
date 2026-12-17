# engkit

四個工程工具共用的內部核心套件與統一 CLI。把各工具重複實作的底層能力（設定、路徑、雜湊、日誌、報表輸出、幾何、資料驗證）抽到同一處，各工具改為依賴 engkit，**行為保持不變**，並用 golden files 對照驗證。

> 狀態：遷移進行中（目前完成 S0 清點、S1 套件骨架）。進度見 [docs/MIGRATION_STATUS.md](docs/MIGRATION_STATUS.md)（S2 起建立），清點結果見 [docs/TOOL_INVENTORY.md](docs/TOOL_INVENTORY.md)。

## 涵蓋的工具

| 工具 | 內容 | 原測試框架 |
|---|---|---|
| dwg_batch_tool | DWG→DXF 批次轉檔（accoreconsole）、ezdxf 解析、SQLite 證據式比對、tkinter GUI | pytest |
| MEP_tray | 3D 正交路徑規劃、避障、規範檢查；DXF 與 Revit 外掛匯出 | pytest |
| scada-rack-dynamo | SCADA 機櫃 CSV 驗證、Excel 清冊與 HTML 儀表板、Dynamo 內嵌程式 | unittest |
| revit-crosscheck | Revit 明細表與設備表／IO List／規範 PDF 交叉比對 | pytest |

## 規則摘要

- 只搬移、不改語意；行為差異先記錄（`docs/SEMANTIC_DIFFS.md`）、確認後才處理，修正不與搬移同 commit。
- 來源檔唯讀：engkit 的任何 API 都不得以寫入模式開啟來源檔。
- engkit 本身只用標準庫；工具依賴放在 extras，選用依賴（ifcopenshell、pdfplumber）缺少時走 `SKIPPED_DEPENDENCY`。
- 完整規則見 [CLAUDE.md](CLAUDE.md)。

## 開發指令

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -e .[dev]
.venv\Scripts\python -m pytest tests\engkit -q
.venv\Scripts\python -m pytest tests\engkit tests\parity -q
.venv\Scripts\python -m mypy --strict
```

- 型別檢查用 mypy `--strict`，範圍是 `src/`（決策見 [docs/DECISIONS.md](docs/DECISIONS.md) D-01）。
- pytest 暫存目錄固定在專案內 `.pytest_tmp`，不用 `%TEMP%`。
- 更新 golden 快照：`.venv\Scripts\python -m pytest tests\parity --update-golden`（只在確認新輸出正確時執行）。
- parity 測試找原工具：有設環境變數 `ENGKIT_SRC_<TOOL>` 就只用它（路徑不存在會直接報錯，用於從原 repo 產生 golden）；沒設就用 `tools/<tool>/`（D-19）。

## 統一 CLI

`engkit` 指令需要重新執行一次 `pip install -e .`，才會產生 `.venv\Scripts\engkit.exe`；在那之前可用 `python -m engkit`。
`validate`、`report`、`env-check` 會以同一個 Python 直譯器執行工具原本的腳本，輸出與 exit code 原樣轉出；原入口都還能用。

| engkit 指令 | 等同原入口 | exit code |
|---|---|---|
| `engkit validate scada-racks <csv>` | `python tools\scada_rack_dynamo\validate_racks.py <csv>` | 0 無錯誤（可有警告）、1 有錯誤或無法讀取 |
| `engkit report scada-racks <csv> [--out DIR] [--force]` | `python tools\scada_rack_dynamo\report_racks.py <csv> [--out DIR] [--force]` | 0 兩個報表都更新；1 資料有錯（含 `--force`）或任一報表失敗 |
| `engkit env-check dwg-batch-tool` | `python tools\dwg_batch_tool\scripts\env_check.py` | 0 環境完整、3 缺 accoreconsole／ezdxf／pip |
| `engkit hash <檔案...>` | （engkit 新增，唯讀） | 0 全部成功、1 有檔案無法讀取（其他檔案照常輸出） |

- 用法錯誤（未知子命令或工具、工具不支援該子命令）exit 2；找不到工具腳本 exit 3（可用環境變數 `ENGKIT_TOOLS_DIR` 指定工具資料夾）。
- `hash` 每行輸出 `<sha256>  <路徑>`；無法讀取的檔案在 stderr 印 `[錯誤] 無法讀取 <路徑>: <例外>`。
- MEP_tray 沒有 CLI；revit-crosscheck 的命令列形狀不同且要求 Python 3.9，不接入（決策 D-17），照原方式 `python -m revit_crosscheck ...` 執行。

終驗結果、遷移總表與第 5 支工具接入 SOP 見 [docs/FINAL_REVIEW.md](docs/FINAL_REVIEW.md)。

## 目錄

```
src/engkit/      共用模組（逐步加入）
tests/engkit/    engkit 單元測試
tests/parity/    新舊實作對照（golden/、inputs/）
docs/            清點、決策、語意差異、遷移狀態
tools/           各工具遷入位置（S2 起）
```
