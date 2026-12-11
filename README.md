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
- parity 測試找原工具的順序：環境變數 `ENGKIT_SRC_<TOOL>` → `tools/<tool>/` → 同層原 repo（過渡期，見 DECISIONS D-02）。

## 目錄

```
src/engkit/      共用模組（逐步加入）
tests/engkit/    engkit 單元測試
tests/parity/    新舊實作對照（golden/、inputs/）
docs/            清點、決策、語意差異、遷移狀態
tools/           各工具遷入位置（S2 起）
```
