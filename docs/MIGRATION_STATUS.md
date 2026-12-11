# 遷移狀態

最後更新：2026-12-11（Task S2）

## 進度

| Task | 內容 | 狀態 |
|---|---|---|
| S0 | 四工具清點、golden 機制 | 完成 |
| S1 | 套件骨架、型別檢查 | 完成 |
| S2 | hashing、logs、config；切換 scada-rack-dynamo | 完成 |
| S3 | paths；切換 dwg_batch_tool 非 GUI 路徑 | 未開始 |
| S4 | exporters | 未開始 |
| S5 | validators | 未開始 |
| S6 | geometry；切換 MEP_tray | 未開始 |
| S7 | 統一 CLI | 未開始 |
| S8 | revit-crosscheck 接入、終驗 | 未開始 |

## 對照表（原函式 → engkit API）

| 工具 | 原位置 | engkit API | 狀態 |
|---|---|---|---|
| scada-rack-dynamo | `validate_racks.main` 的 `sys.stdout.reconfigure(errors="backslashreplace")` | `engkit.logs.safe_console_output` | 已切換 |
| scada-rack-dynamo | `report_racks.main` 同上 | `engkit.logs.safe_console_output` | 已切換 |
| dwg_batch_tool | `convert_single.sha256` | `engkit.hashing.sha256_file` | API 已有，未切換（S3） |
| dwg_batch_tool | `convert_single.copy_hashed` | `engkit.hashing.copy_hashed` | API 已有，未切換（S3） |
| dwg_batch_tool | `pipeline` 的 file_id／parsed_at | `engkit.hashing.sha256_text`／`utc_timestamp` | API 已有，未切換 |
| dwg_batch_tool | `common.log_error`（資料夾形式） | `engkit.logs.log_error` | API 已有，未切換（S3） |
| dwg_batch_tool | `pipeline.py` 錯誤行 `file=… stage=…` | `engkit.logs.format_error` | API 已有，未切換 |
| dwg_batch_tool | `common.decode_console` | `engkit.logs.decode_console` | API 已有，未切換（S3） |
| dwg_batch_tool | `common.load_config` | `engkit.config.load_config` | 只比對記錄（C-1～C-5），未切換 |
| dwg_batch_tool | `common.resolve` | `engkit.config.resolve_path` | 只比對記錄，未切換 |
| MEP_tray | `versioning.file_sha256` | `engkit.hashing.sha256_file`（結果相同） | 未切換 |
| revit-crosscheck | `cli.load_config`（`utf-8-sig`） | `engkit.config.load_config(encoding="utf-8-sig")` | 未切換（必填鍵檢查不屬 config） |

## 語意差異決策

見 [SEMANTIC_DIFFS.md](SEMANTIC_DIFFS.md)：S2 共 H-1～H-6、L-1～L-6、C-1～C-7。

## 遺留項

- scada 的 config 無切換對象（C-6）：預設 CSV 路徑的組法移到 S3（paths）。
- errors.log 四欄位只在 dwg pipeline 使用（L-2）；是否統一其他呼叫點屬行為修正，待確認。
- JSON 物件雜湊不收進 engkit（H-5）。
- scada `DynamoSyncTest` 既有失敗（`.dyn` 內嵌程式未同步），不在 engkit 範圍。

## 測試基線

| 套件 | 結果 |
|---|---|
| `pytest tests\engkit tests\parity` | 47 passed（engkit 37、parity 10） |
| scada-rack-dynamo unittest | 85 ran，84 passed，1 failed（既有 DynamoSyncTest） |
| dwg_batch_tool pytest | 547 passed（原 repo，S3 改在 `tools/` 重測） |
| MEP_tray pytest | 821 passed、1 skipped（`tools/` 快照） |
| revit-crosscheck pytest | 34 passed |
| `mypy --strict` | 零錯誤（4 個檔） |
