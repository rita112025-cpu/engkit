# 遷移狀態

最後更新：2026-12-11（Task S8）

## 進度

| Task | 內容 | 狀態 |
|---|---|---|
| S0 | 四工具清點、golden 機制 | 完成 |
| S1 | 套件骨架、型別檢查 | 完成 |
| S2 | hashing、logs、config；切換 scada-rack-dynamo | 完成 |
| S3 | paths；切換 dwg_batch_tool 非 GUI 路徑 | 完成 |
| S4 | exporters | 完成（HTML 樣板不統一，D-12） |
| S5 | validators | 完成（只切換 scada；dwg 無對應檢查，D-13） |
| S6 | geometry；切換 MEP_tray | 完成：只盤點、不建模組、不切換（D-15） |
| S7 | 統一 CLI | 完成（scada validate/report、dwg env-check、hash；D-16） |
| S8 | revit-crosscheck 接入、終驗 | 完成（revit-crosscheck 不切換，D-17；終驗見 FINAL_REVIEW.md） |

## 對照表（原函式 → engkit API）

| 工具 | 原位置 | engkit API | 狀態 |
|---|---|---|---|
| scada-rack-dynamo | `validate_racks.main` 的 `sys.stdout.reconfigure(errors="backslashreplace")` | `engkit.logs.safe_console_output` | 已切換 |
| scada-rack-dynamo | `report_racks.main` 同上 | `engkit.logs.safe_console_output` | 已切換 |
| dwg_batch_tool | `convert_single._short_path` | `engkit.paths.short_path`（compat 別名 `_short_path`） | 已切換 |
| dwg_batch_tool | `convert_single._script_safe` | `engkit.paths.is_script_safe`（compat 別名） | 已切換 |
| dwg_batch_tool | `convert_single.safe_tmpdir` | `engkit.paths.safe_tmpdir`（compat 轉發；其他批次模組仍經 convert_single 匯入） | 已切換 |
| dwg_batch_tool | `convert_batch._ansi_ok` | `engkit.paths.is_ansi_representable`（compat 別名） | 已切換 |
| dwg_batch_tool | `convert_batch` 寫入權限檢查 | `engkit.paths.require_writable` | 已切換 |
| dwg_batch_tool | `pipeline.run_multiformat` 輸入／輸出關係檢查 | `engkit.paths.ensure_output_outside_inputs` | 已切換 |
| dwg_batch_tool | `pipeline.run_multiformat` 輸出樹排除 | `engkit.paths.is_within` | 已切換 |
| dwg_batch_tool | `fontfix.check_folders`（規則方向相反，P-4） | — | 不切換 |
| dwg_batch_tool | `analyze_dxf.write_csv` | `engkit.exporters.write_csv`（compat 別名） | 已切換 |
| dwg_batch_tool | `find_scada._write` | `engkit.exporters.write_csv`（compat，以 `_write` 匯入） | 已切換 |
| dwg_batch_tool | `layerstd.write_csv(path, fields, rows)` | 薄包裝呼叫 `engkit.exporters.write_csv(..., make_parents=True)` | 已切換 |
| dwg_batch_tool | `engineering_data.Store._csv` | 薄包裝呼叫 `engkit.exporters.write_csv(..., make_parents=True)` | 已切換 |
| dwg_batch_tool | `dwgdiff`、批次逐筆附加 CSV、`pipeline._publish`、JSON 寫出 | — | 不切換（E-2、E-4、E-7） |
| scada-rack-dynamo | `validate_racks.Issue`、`ERROR`、`WARNING` | `engkit.validators`（同名匯入） | 已切換 |
| scada-rack-dynamo | `validate_racks._finite` | `engkit.validators.parse_finite`（compat 別名 `_finite`） | 已切換 |
| scada-rack-dynamo | 編號重複鍵 `.casefold()`、`main` 計數與 exit code | `duplicate_key`、`count_levels`、`exit_code` | 已切換 |
| dwg_batch_tool | `layerstd` 嚴重度、`cross_reference`／`analyze_excel` 狀態值 | — | 不切換（V-4、V-5，D-13） |
| revit-crosscheck、MEP_tray | 差異種類、`Finding.status` | — | 只盤點（V-6；MEP 於 S6 確認不切換，revit-crosscheck 於 S8 再評估） |
| MEP_tray | `geometry.Box`、`segment_box`、`dist`、`nearest_points`；`export_revit.coordinate_system` 的 Rz 軸向量；`router` 正交路徑 | — | 不切換（G-1～G-3，D-15） |
| scada-rack-dynamo | `scada_racks.plan_group` 並排、偏移、`create_rack` 旋轉 | — | 不切換（G-4，D-15） |
| scada-rack-dynamo | `report_racks.replace_atomically` | `engkit.exporters.replace_atomically` | 已切換 |
| dwg_batch_tool | `convert_single.sha256` | 薄包裝呼叫 `engkit.hashing.sha256_file`（保留 `n` 參數） | 已切換 |
| dwg_batch_tool | `engineering_data.digest` | 薄包裝呼叫 `engkit.hashing.sha256_file` | 已切換 |
| dwg_batch_tool | `convert_single.copy_hashed` | 薄包裝呼叫 `engkit.hashing.copy_hashed` | 已切換 |
| dwg_batch_tool | `pipeline` 的 file_id／parsed_at（單行內嵌運算式） | `engkit.hashing.sha256_text`／`utc_timestamp` | 不切換（H-7） |
| dwg_batch_tool | `common.log_error` | 保留 `cfg`／資料夾兩種呼叫，寫入改呼叫 `engkit.logs.log_error` | 已切換 |
| dwg_batch_tool | `pipeline.py` 錯誤行 `file=… stage=…` | `engkit.logs.format_error` | 不切換（H-7：單行內嵌，格式相同但改寫呼叫點無實益） |
| dwg_batch_tool | `common.decode_console` | `engkit.logs.decode_console`（`common` 重新匯出，呼叫點不變） | 已切換 |
| dwg_batch_tool | `common.load_config` | 薄包裝呼叫 `engkit.config.load_config(ROOT, path)`；找不到設定時轉回一般 `FileNotFoundError`（C-8） | 已切換 |
| dwg_batch_tool | `common.resolve` | 薄包裝呼叫 `engkit.config.resolve_path(cfg, key, ROOT)` | 已切換 |
| MEP_tray | `versioning.file_sha256` | `engkit.hashing.sha256_file`（結果相同） | 未切換 |
| revit-crosscheck | `cli.load_config`（`utf-8-sig`） | `engkit.config.load_config(encoding="utf-8-sig")` | 未切換（必填鍵檢查不屬 config） |

## 語意差異決策

見 [SEMANTIC_DIFFS.md](SEMANTIC_DIFFS.md)：S2 共 H-1～H-6、L-1～L-6、C-1～C-7；S3 共 P-1～P-8；S4 共 E-1～E-7；S5 共 V-1～V-6；S6 共 G-1～G-5；S7 共 CLI-1～CLI-4。

## 遺留項

- scada 預設 CSV 路徑（以腳本資料夾為準）與 MEP 輸出沙箱：S3 只記錄（P-8），不切換。
- dwg 的 hashing／logs／config 已於 2026-12-17 切換（計畫外追加）；`pipeline` 單行內嵌的雜湊／時間／錯誤格式不切換（H-7）。
- errors.log 四欄位只在 dwg pipeline 使用（L-2）；2026-12-17 決定維持現狀，不統一（D-19）。
- JSON 物件雜湊不收進 engkit（H-5）；JSON 寫出不收（E-7）。
- HTML 樣板不統一（D-12）；revit-crosscheck CSV 不切換（E-3、D-17）。
- `float()` 接受底線與全形數字（V-3）；2026-12-17 決定維持接受（D-19）。
- revit-crosscheck 不接入 CLI（D-17），exit 2 照原行為，不需對應。
- scada `DynamoSyncTest` 既有失敗（`.dyn` 內嵌程式未同步），不在 engkit 範圍；2026-12-17 決定先不動（D-19），需在 Revit／Dynamo 實跑驗收才能處理。

## 測試基線

| 套件 | 結果 |
|---|---|
| `pytest tests\engkit tests\parity` | 139 passed（engkit 102、parity 37） |
| scada-rack-dynamo unittest | 85 ran，84 passed，1 failed（既有 DynamoSyncTest） |
| dwg_batch_tool pytest（`tools/`） | 切換前後皆 521 passed、26 skipped（skip 皆為 accoreconsole 未設定）；engkit `.venv` 與原 venv（未安裝 engkit，經 bootstrap）結果相同 |
| MEP_tray pytest | 821 passed、1 skipped、26 deselected（`tools/`；S8 重跑相同） |
| revit-crosscheck pytest | 34 passed（`tools/`；S8 重跑相同）；CLI golden 2 組 |
| `mypy --strict` | 零錯誤（10 個檔） |
