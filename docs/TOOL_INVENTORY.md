# 四工具清點（Task S0）

盤點日期：2026-12-11。本檔只記錄事實，不含修正；與 CLAUDE.md 契約不一致處列在第 6 節，待確認後才進 `SEMANTIC_DIFFS.md`。

## 1. 來源與版本

| 工具 | 原始碼位置（過渡期，唯讀） | 基準 commit | 工作樹狀態 |
|---|---|---|---|
| dwg_batch_tool | `D:\github\dwg_batch_tool` | `7fbbf07`（2026-12-09） | `README.md` 未提交修改、`.pytest_review_tmp/` 未追蹤 |
| MEP_tray | `D:\github\MEP_tray` | `7075389`（2026-11-10） | 2 個 `.cs` 未提交修改；`mep_tray/hanger_batch_csv.py`、`tests/test_hanger_batch_csv.py`、`start_webui.bat` 未追蹤 |
| scada-rack-dynamo | `D:\github\dynamo-main\SCADA機櫃`（`dynamo` repo 的子資料夾） | `eedbad7`（2026-11-24） | 乾淨 |
| revit-crosscheck | `D:\github\revit-crosscheck` | `1f6791d`（2026-11-10） | 乾淨 |

- scada-rack-dynamo 沒有獨立 repo；`D:\github\dynamo`（`75f2daf`，2026-11-18）是較舊的版本，不採用（見 DECISIONS D-03）。
- dwg_batch_tool 內有 `.claude/worktrees/`（417 個 .py），不屬於工具本體，盤點已排除。

## 2. 逐工具清單

### 2.1 scada-rack-dynamo

| 檔案 | 行數 | 角色 | 可在 Revit 外執行 |
|---|---|---|---|
| `validate_racks.py` | 206 | CSV 完整性檢查，唯讀 | 是 |
| `report_racks.py` | 311 | Excel 設備清冊＋HTML 儀表板 | 是（Excel 需 openpyxl） |
| `scada_racks.py` | 596 | Dynamo 內嵌程式：族群、放置、NWC/RVT 匯出 | 否（clr / RevitAPI） |
| `excel_rack_families.py` | 233 | Excel 機櫃表 → CSV 與 Dynamo 程式 | 前半是，後半內嵌 Revit |

- 測試框架：unittest，`tests/` 8 個檔。
- **現行基線：85 個測試、84 通過、1 失敗**（`tools/` 快照與原 repo 相同；engkit `.venv` 需安裝 `.[scada]` 才有 openpyxl，否則 65 個中 2 個 import 錯誤）（CLAUDE.md 寫 79 個，已過時）。
  - 失敗：`test_rack_families.DynamoSyncTest.test_embedded_python_matches_source`。`SCADA_Racks_SoW_V6.dyn` 內嵌的 Python 與 `scada_racks.py` 不同步（`family_defaults` 簽章不同），屬原工具既有狀態，engkit 不修。
- 依賴：標準庫；`openpyxl`（僅 report 的 Excel 輸出）；Revit/Dynamo（`scada_racks.py`）。
- 沒有設定檔：CSV 路徑由命令列參數給，預設是工具資料夾內的 `SCADA_Racks_SoW_V6.csv`。

### 2.2 dwg_batch_tool

- 主程式：`app.py`（1879 行，tkinter GUI）＋ `scripts/` 46 個模組（共約 11,300 行）。
- 測試框架：pytest，`pytest.ini` 設 `--basetemp=.pytest_tmp -rs`、marker `accore`；CLAUDE.md 記錄 325 collected，無 AutoCAD 時約 301 passed / 24 skipped（本次基線見 2.5）。
- 依賴：`ezdxf`、`openpyxl>=3.1`、`pandas>=2.2`、`PyMuPDF>=1.24`、`python-docx>=1.1`；選用 `ifcopenshell>=0.8`、`pdfplumber>=0.11`；dev `pytest-cov`。外部執行檔 `accoreconsole.exe`。
- 設定檔：`config.json`（不進版控）／`config.example.json`（範本）。

### 2.3 MEP_tray

- 套件 `mep_tray/` 21 個模組（核心：`router.py`、`supports.py`、`versioning.py`、`export_dxf.py`、`export_revit.py`、`webui.py`）；`revit/` 為 C# Revit 外掛（不在 engkit 範圍）。
- 測試框架：pytest；`pytest.ini` 預設排除 `autocad`、`revit`、`slow` marker。
- 依賴：`requirements.txt` 只有 `ezdxf>=1.3,<2`。
- 專案 `venv/` 內沒有安裝 pytest；本次基線改用 dwg_batch_tool 的 `.venv` 執行（見 2.5）。

### 2.4 revit-crosscheck

- 套件 `revit_crosscheck/`：`cli.py`、`readers.py`、`pdf_reader.py`、`compare.py`、`report.py`、`normalize.py`（共約 560 行）。
- 測試框架：pytest，`tests/` 2 個檔；**基線 34 passed**。
- 依賴：`openpyxl>=3.0`；選用 `pdfplumber>=0.10`；dev `reportlab`。`requires-python >=3.9`。
- 原碼已提供，**不再是「待補」**；尚缺的是 golden 快照（排在 S8）。

### 2.5 測試基線（本次實跑）

| 工具 | 框架 | 結果 |
|---|---|---|
| scada-rack-dynamo | unittest | 85 ran，84 passed，1 failed（DynamoSyncTest，既有） |
| revit-crosscheck | pytest | 34 passed |
| dwg_batch_tool | pytest | **547 passed**、0 skipped（本機有 accoreconsole，`accore` 測試有執行） |
| MEP_tray | pytest（預設排除 autocad/revit/slow） | **840 passed、2 failed、2 skipped、26 deselected** |

- dwg_batch_tool：CLAUDE.md 記的 325 collected／約 301 passed＋24 skipped 已過時；S3 的「維持基線」應改以 547 為準，無 AutoCAD 環境的數字需在該環境另測。
- MEP_tray 以**已提交內容**（`tools/mep_tray`，`7075389`）重測：**821 passed、1 skipped、26 deselected、0 failed**。原 repo 工作樹的 2 個失敗確認來自未提交修改，S2 起以 821 為基線。
- （原 repo 工作樹結果）MEP_tray 兩個失敗：`test_addin_manifest::test_inventory_default_folder_and_no_hardcoded_rules`、`test_docs::test_architecture_mentions_every_module_and_existing_tests`。推測與工作樹未提交的 `.cs` 修改及未追蹤的 `hanger_batch_csv.py` 有關（未驗證）；以已提交內容匯出到 `tools/` 後需重測。
- 執行方式：dwg_batch_tool 與 MEP_tray 都以 `D:\github\dwg_batch_tool\.venv` 的 Python 3.12.10 執行，`--basetemp` 指向工作階段暫存區，未寫入原 repo。

## 3. 橫切能力分布（原函式位置）

| 能力 | dwg_batch_tool | scada-rack-dynamo | MEP_tray | revit-crosscheck |
|---|---|---|---|---|
| config | `scripts/common.py: load_config`（config.json → config.example.json → FileNotFoundError）、`resolve`（相對路徑以 ROOT 為基準） | 無設定檔；argv＋`DEFAULT_CSV` | `rules.py`（`rules.json` 讀取＋`validate_rules`）；`MEP_OUTPUT_ROOT` 環境變數 | `cli.py: load_config`（mapping JSON，`utf-8-sig`，缺 key 時 ValueError） |
| 路徑 | `convert_single.py: safe_tmpdir / _short_path / _script_safe`；`pipeline.py: run_multiformat`（輸出樹排除、輸出不得等於來源）、`scan` | `validate_racks.check_groups`、`report_racks.expected_room`（CSV 相對模型路徑，normpath＋normcase） | `paths.py: output_root / check_run_id / _inside / run_dir / out_path`（防 `../` 逸出、檔名白名單） | `cli.py`（`--out` 預設 `crosscheck-report`） |
| 雜湊 | `convert_single.py: sha256`（1 MiB 分塊）、`copy_hashed`；前後比對在 `convert_single`、`convert_batch`、`fontfix_batch`、`layerbatch`、`textbatch`、`proxybatch`；`pipeline.py` 的 file_id＝路徑字串的 sha256；`evidence_schema.py` 物件 JSON 雜湊 | 無 | `versioning.py: file_sha256`（1 MiB 分塊）、`hash_obj`（正規化 JSON）、`code_sha256`；`export_dxf.py` 內容雜湊 | 無 |
| 日誌 | `common.py: log_error` → `output/logs/errors.log`，格式 `[ISO 時間] 訊息`；`decode_console`（accoreconsole UTF-16 BOM → utf-16-le → utf-8 → mbcs）；`batch_common.log_line` | stdout 逐行 `[等級] 編號 欄位: 訊息` | 無集中日誌 | stderr `錯誤：…` |
| 匯出 | `analyze_dxf.write_csv`、`pipeline._empty_reports`（無資料仍寫表頭）、`pipeline._publish`（先 staging 再搬、舊檔移開）、`convert_single.publish_dxf`（跨磁碟 staging）、`layerstd` HTML | `report_racks.replace_atomically`（`.<name>.tmp` → `os.replace`，失敗保留舊檔）、`write_xlsx`、`render_html` | `hanger_batch_csv.py`（CSV `\r\n`、`os.replace`）、`report.py` HTML、`export_dxf.py`、`export_revit.py: write_model` | `report.py: write_csv`（`utf-8-sig`）、`write_html` |
| 幾何 | 無（解析 DXF，不做座標運算） | `scada_racks.plan_group`：同房間並排（`k*(w+ROOM_RACK_GAP_MM)`）、原點排列、偏移（mm）、`math.radians(旋轉度)`；依賴 Revit `XYZ` | `geometry.py: Box / segment_box / dist / nearest_points`；`router.py`（A* 正交路徑、`_simplify`、`place_hangers`、`check_bend_legs`）；內部單位為**公尺** | 無 |
| 驗證 | `cross_reference.py`（`match_basis`、`compliance_status`）、`scada_rules.py`、`dxfcheck.py`、`read_valid_dxf`（`DXF_VALID/INVALID`） | `validate_racks.validate`（錯誤／警告分類） | `rules.validate_rules`、`compliance.py`、`supports.py` 校正檢查 | `compare.py`（數值不符／文件沒有／模型沒有／編號重複／無法解析數字） |
| exit code | 0 成功；3 環境缺失（`env_check`、`--this-run` 無紀錄）；CLI 失敗、缺依賴、`OCR_REQUIRED`、停止 → 非零 | 0／1（有 `[錯誤]` 或報表未全部更新） | 未盤點到統一 CLI（webui 為主） | 0 無差異／1 有差異／**2 設定或檔案錯誤** |

## 4. 不可變紅線

### 4.1 dwg_batch_tool
- 凍結：Retrieval／RAG、Ollama、Dify、Open WebUI、production automation、新 parser。相關模組現存 `scripts/evidence_search.py`、`scripts/structured_query.py`（engkit 不得匯入、包裝或接線）。
- 核准狀態文字逐字保留：`Human Engineering Approval: NOT APPROVED`、`Production Approval: NOT APPROVED`、`Production Approval for BOQ parser: NOT APPROVED`。
- DWG 唯讀（accoreconsole `/readonly`）；轉檔前後 SHA-256 比對，不一致即判失敗。
- 不用 ODA、COM/ActiveX、外部 API、OCR（無文字影像頁標 `OCR_REQUIRED`，不執行 OCR）。
- 固定詞彙（逐字，不得新增同義值）：
  - 比對結果：`EXACT_MATCH`、`NORMALIZED_MATCH`、`RELATED`、`MISMATCH`、`MISSING_A`、`MISSING_B`、`UNCERTAIN`、`NOT_APPLICABLE`（CLAUDE.md 稱「match_basis 八類」，實際上這八個是結果分類，見 6.6）。
  - `match_basis`：`GUID_EXACT`、`HANDLE_EXACT`、`NAME`、`MISSING_IDENTIFIER`、`UNSUPPORTED_IDENTIFIER_TYPE`（及空字串），尚未窮舉 `cross_reference.py` 全部分支。
  - `compliance_status`：`NOT_EVALUATED`、`SUPPORTED`、`NOT_SUPPORTED`、`INSUFFICIENT_EVIDENCE`。
  - `evidence_level`：`PARSED`、`DERIVED`、`MANUAL`（DB CHECK 約束）；README 另稱不改寫 `SOURCE`。
  - 狀態：`SKIPPED_DEPENDENCY`、`OCR_REQUIRED`、`EMPTY_PAGE`、`MATCH_UNCERTAIN`、`DXF_VALID`、`DXF_INVALID`。

### 4.2 scada-rack-dynamo
- `validate_racks.py` 唯讀（讀 CSV 與 `建築模型房間快取.json`，不寫任何檔）。
- 分類：`錯誤` → exit 1；`警告`（備註含「待確認」、找不到模型且快取無資料、房間關鍵字未命中）→ 不影響 exit。
- 輸出格式：`[等級] 編號 欄位: 訊息`，最後一行 `共 N 台；錯誤 E、警告 W`。
- 編號重複以 `casefold` 判斷（與 `scada_racks.build_families` 一致）。
- `report_racks.py`：有錯誤時不輸出，除非 `--force`（報表標示「資料有錯誤（以 --force 輸出），請先修正 CSV」，exit 仍 1）；只有資料無錯誤且兩個檔都更新才 exit 0；單檔失敗保留舊檔並繼續另一個檔。
- Excel：`=` 開頭文字保持文字，不成為公式；控制字元以 `�` 取代（僅 --force 可達）。
- `scada_racks.py` 是 Dynamo 內嵌程式，修改後 `.dyn` 必須重新貼入（DynamoSyncTest 守這件事）。

### 4.3 MEP_tray
- DXF R2010、單位 mm（座標＝m×1000）、3DFACE 盒（非 3DSOLID）；圖層與屬性塊常數在 `export_dxf.py`。
- 輸出只經 `paths.py` 取得，限制在 `output/<run_id>/`，run_id 與檔名白名單、副檔名白名單。
- `versioning.py` 的雜湊定義（input／rules／rules_snapshot／result、明確排除 run_id／路徑／時間）屬可重現性承諾，不可改變正規化方式。
- 無網路呼叫。

### 4.4 revit-crosscheck
- exit code 0／1／2 語意（見第 3 節）；CSV 以 `utf-8-sig` 輸出、欄名中文固定（類型、編號、欄位、模型值、文件值、說明、模型出處、文件出處）。

## 5. 依賴總表

| 套件 | dwg | scada | MEP | revit-cc | 備註 |
|---|---|---|---|---|---|
| ezdxf | 必要 | – | 必要（>=1.3,<2） | – | |
| openpyxl | 必要（>=3.1） | 選用（report） | – | 必要（>=3.0） | |
| pandas | 必要 | – | – | – | |
| PyMuPDF | 必要 | – | – | – | |
| python-docx | 必要 | – | – | – | |
| ifcopenshell | 選用 | – | – | – | |
| pdfplumber | 選用 | – | – | 選用 | |
| reportlab | – | – | – | dev | 測試產生 PDF |

## 6. 與 CLAUDE.md 契約不一致（待確認，未修改任何東西）

1. **errors.log 欄位**：CLAUDE.md 寫固定四欄 file／stage／exception type／message。實際 `common.log_error` 只寫 `[時間] 自由文字`；只有 `pipeline.py` 以 `file=… stage=… 訊息` 的格式呼叫，其他呼叫點是 `來源 -> 狀態 rc=… 錯誤`、`find_scada 檔案: 例外型別: 訊息` 等多種格式。
2. **缺 openpyxl 的行為**：CLAUDE.md 寫 report_racks 記 `SKIPPED_DEPENDENCY`。實際 `report_racks.py` 印出 `SCADA_設備清冊.xlsx: 保留舊檔：未安裝 openpyxl（不會自動安裝）`，failed+1，exit 1，HTML 仍更新；字串 `SKIPPED_DEPENDENCY` 只出現在 dwg_batch_tool。
3. **ASCII 暫存資料夾優先序**：CLAUDE.md 列 `output\logs\tmp` → 8.3 短路徑 → `%TEMP%` → `C:\Users\Public`。實際 `safe_tmpdir` 是三個候選 `logs\tmp`、`%TEMP%\dwg_batch_tool\<路徑雜湊前 16 碼>`、`%PUBLIC%\dwg_batch_tool\<同>`，**每個候選**先試原路徑再試其 8.3 形式。
4. **exit code**：CLAUDE.md CLI 契約為 0／1／3。revit-crosscheck 以 **2** 表示設定或檔案錯誤；scada 讀檔失敗回 1 不是 3。
5. **單位**：CLAUDE.md 寫 geometry「不做單位換算」。MEP_tray 內部以公尺計算、DXF 輸出時 ×1000 轉 mm；scada 以 mm 讀 CSV、乘 `MM` 常數轉 Revit 內部單位（英尺）。兩者的換算都是工具自身行為，抽進 engkit 時需決定換算留在工具端。
6. **「match_basis 八類」**：八類其實是 cross-reference 結果分類（EXACT_MATCH…NOT_APPLICABLE）；`match_basis` 是另一組值（GUID_EXACT 等）。兩組都要逐字保留。
7. **ODA**：MEP_tray `export_dxf.py` 偵測到 ODA File Converter 時會轉 DWG，與紅線 6「不使用 ODA」衝突。engkit 不得抽取或包裝這段；是否對 MEP_tray 適用紅線需使用者確認。
8. **scada 測試數**：CLAUDE.md／計畫寫 79，實際 85（1 個既有失敗）。
9. **config 模組對 scada 無切換對象**：scada 沒有 config 檔；S2 計畫「切換 scada 的設定」實際只有 argv／預設 CSV 路徑可對應。
10. **Python 版本下限**：revit-crosscheck 宣告 `>=3.9`，engkit 為 3.10+。
