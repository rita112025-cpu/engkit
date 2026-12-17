# 語意差異紀錄

規則（CLAUDE.md 第 7 節）：同名或同功能、語意不同時，engkit 取交集行為，差異以參數顯式化；不夾帶修正。
每條寫：各工具現況 → engkit 決策 → 狀態。

## S2：hashing

| # | 項目 | dwg_batch_tool | MEP_tray | scada / revit-cc | engkit 決策 |
|---|---|---|---|---|---|
| H-1 | 檔案 SHA-256 | `convert_single.sha256(p, n=1<<20)`：`rb`、1 MiB 分塊、hexdigest | `versioning.file_sha256(path)`：同演算法、同分塊 | 無 | `hashing.sha256_file(path, chunk_size=1<<20)`，兩者結果逐位元相同，可直接取代 |
| H-2 | 複製並計算雜湊 | `copy_hashed(src, dest)`：建父目錄；讀一次同時寫副本與算雜湊；OSError 時刪除部分副本再拋出 | 無 | 無 | `hashing.copy_hashed` 照搬 |
| H-3 | 前後比對時機 | 轉檔／批次**前**記 `sha_before`，結束後重算比對；不一致判失敗（convert_single、convert_batch、fontfix_batch、layerbatch、textbatch）；proxybatch 比對的是**輸出端** `dest` 的前後值 | `versioning.verify` 比對 manifest 內記錄的檔案大小＋雜湊 | 無 | 提供 `hashing.is_unchanged(path, before)`；何時取 before、失敗怎麼標記仍由呼叫端決定（時機不收進 engkit） |
| H-4 | 字串雜湊 | `pipeline` 的 `file_id = sha256(str(path).encode())`（UTF-8，取全長）；`safe_tmpdir` 取前 16 碼；`_parse_cad` 取前 12 碼 | 無 | 無 | `hashing.sha256_text(text)` 回傳全長；截斷長度由呼叫端決定 |
| H-5 | JSON 物件雜湊 | `evidence_schema`：`json.dumps(ensure_ascii=False, sort_keys=True, default=str)`，預設分隔符 | `versioning.canonical_json`：先 `_norm` 正規化、`separators=(",", ":")`、`allow_nan=False` | 無 | **不收進 engkit**：兩者輸出不同且都是各自的可重現性承諾，合併會改變既有雜湊值 |
| H-6 | UTC 時間 | `pipeline` 的 `parsed_at = datetime.now(timezone.utc).isoformat()`（含微秒、`+00:00`） | `versioning` 的 `created_at`（未比對格式） | 無 | `hashing.utc_timestamp()` 照 dwg 格式；MEP 不切換 |

## S2：logs

| # | 項目 | 現況 | engkit 決策 |
|---|---|---|---|
| L-1 | errors.log 行格式 | dwg `common.log_error`：`[YYYY-MM-DDTHH:MM:SS] 訊息`（本機時間、秒）、UTF-8、附加模式、自動建資料夾；位置 `output_dir/logs` 或直接給資料夾 | `logs.log_error(log_dir, message)` 照搬格式；決定 `output_dir/logs` 的部分留在 dwg（依賴 config） |
| L-2 | 四欄位（file／stage／exception type／message） | 只有 dwg `pipeline.py` 以 `file=<路徑> stage=<種類> <例外型別>: <訊息>` 呼叫；其他呼叫點是 `來源 -> 狀態 rc=… 錯誤`、`find_scada 路徑: 型別: 訊息`、`env_check FAIL` 等自由格式 | `logs.format_error(file, stage, exc)` 產生 pipeline 的格式；**不**強制其他呼叫點改格式（會改變 errors.log 內容）。CLAUDE.md「欄位固定」的描述與現況不符，待確認是否在遷移後另行統一（屬行為修正，需獨立 commit） |
| L-3 | accoreconsole 輸出解碼 | dwg `decode_console`：BOM → utf-16；前 200 位元組含 `\x00` → utf-16-le；再試 utf-8、`mbcs`；全失敗 utf-8 replace | `logs.decode_console` 照搬。`mbcs` 只在 Windows 存在，非 Windows 會在該步拋 `LookupError`（原行為，保留） |
| L-4 | 主控台輸出不崩潰 | scada `validate_racks.main`、`report_racks.main`：`sys.stdout.reconfigure(errors="backslashreplace")`（cp950 主控台）；dwg 無此設定 | `logs.safe_console_output(stream)`；scada 兩個入口切換 |
| L-5 | 批次文字日誌 | dwg `batch_common.log_line`：`YYYY-MM-DD HH:MM:SS  訊息`（兩個空白）並 flush | S2 不收；與 errors.log 格式不同，S4（exporters）再評估 |
| L-6 | 問題清單輸出 | scada：stdout `[等級] 編號 欄位: 訊息`；revit-cc：stderr `錯誤：…` | 屬 validators（S5） |

## S2：config

| # | 項目 | 現況 | engkit 決策 |
|---|---|---|---|
| C-1 | 設定檔來源 | dwg `load_config(path=None)`：有指定路徑就直接開（不存在時一般 `FileNotFoundError`）；沒指定時 `ROOT/config.json` → `ROOT/config.example.json` → 都沒有時 `FileNotFoundError("找不到設定檔：…（也找不到 …）。請複製 config.example.json 為 config.json 後再修改路徑。")` | `config.load_config(root, path=None)`；找不到時拋 `ConfigNotFoundError`（`FileNotFoundError` 子類別、訊息逐字相同、`exit_code = 3`），既有 `except FileNotFoundError` 不受影響 |
| C-2 | 編碼 | dwg：`utf-8`（BOM 會讓 json 失敗）；revit-cc `load_config`：`utf-8-sig` | 參數 `encoding="utf-8"`（dwg 預設）；revit-cc 遷移時傳 `utf-8-sig` |
| C-3 | 必填鍵檢查 | dwg：無（`cfg[key]` 缺鍵拋 `KeyError`）；revit-cc：`model.key`、`docs.key`、`fields[*].name/model/docs` 缺少拋 `ValueError`（exit 2） | engkit 不做必填鍵檢查（屬 validators／各工具 schema）；revit-cc 的 exit 2 見 TOOL_INVENTORY 6.4 |
| C-4 | 相對路徑基準 | dwg `resolve(cfg, key)`：絕對路徑原樣；相對路徑接在工具根目錄（`ROOT`）；空字串得到 `ROOT` 本身 | `config.resolve_path(cfg, key, root)` 照搬，含空字串行為（不改成錯誤） |
| C-5 | 缺必要環境 → exit 3 | dwg `env_check.main`：accoreconsole／ezdxf／pip 任一缺 → 寫 errors.log `env_check FAIL`、exit 3；`--this-run` 無紀錄 → exit 3 | `config.EXIT_ENV_MISSING = 3` 常數；env_check 本身屬 S7（CLI） |
| C-6 | scada 設定 | 無設定檔；CSV 路徑由 argv 給，預設工具資料夾內 `SCADA_Racks_SoW_V6.csv` | **S2 無可切換對象**。預設路徑的組法屬 paths，移到 S3 |
| C-7 | MEP_tray 設定 | `rules.json` 經 `rules.validate_rules`；輸出根目錄由 `MEP_OUTPUT_ROOT` 環境變數覆寫 | 不切換（規則檔是領域 schema，不是工具設定） |

## S3：paths

| # | 項目 | 現況 | engkit 決策 |
|---|---|---|---|
| P-1 | 暫存資料夾優先序 | dwg `safe_tmpdir`：候選 `logs\tmp`、`%TEMP%\dwg_batch_tool\<token>`、`%PUBLIC%\dwg_batch_tool\<token>`（無 PUBLIC 時 `C:\Users\Public`）；**每個候選**建立後先試原路徑、再試其 8.3 短路徑；需 ASCII、無空白、可寫。token＝`logs` 解析後路徑的 SHA-256 前 16 碼。CLAUDE.md 把 8.3 寫成獨立的第二順位，與實作不符 | `paths.safe_tmpdir` 照實作；`temp_root`／`public_root` 參數只為測試注入，預設與原行為相同。CLAUDE.md 描述待更正 |
| P-2 | 8.3 短路徑 | `GetShortPathNameW`，失敗（不存在、非 Windows、停用 8.3）回原字串 | `paths.short_path` 照搬 |
| P-3 | ANSI 可表示性 | dwg `convert_batch._ansi_ok`：`mbcs` 往返相同且不含 `"`；例外一律 False | `paths.is_ansi_representable` 照搬；不可表示時「複製成 ASCII 名稱唯讀副本」的動作留在 convert_batch |
| P-4 | 輸出與輸入的關係 | dwg `pipeline`：輸入等於輸出或在輸出內 → `ValueError`（英文訊息）；輸出在輸入內 → 允許並排除輸出樹。dwg `fontfix.check_folders`：輸出等於輸入或**輸出在輸入內** → 回傳中文錯誤字串（規則方向相反） | `paths.ensure_output_outside_inputs` ＋ `paths.is_within` 只取 pipeline 語意；fontfix 規則不同，不切換（記錄） |
| P-5 | 輸出樹排除 | pipeline 有；`batch_convert.list_dwg` 沒有（只收 `.dwg`，輸出為 `out\dxf\*.dxf`，實際不會互相干擾） | 不改 list_dwg |
| P-6 | 寫入權限 | dwg `convert_batch`：`os.access(W_OK)` 失敗 → `PermissionError("no write permission: <資料夾>")`；`batch_convert` 以寫入探測檔 `.write_test` 確認 | `paths.require_writable` 對應前者；探測檔做法不同，不切換 |
| P-7 | 長路徑 | dwg 沒有專門處理（無 `\\?\` 前綴、無 MAX_PATH 檢查）；長路徑造成的 mkdir 失敗由 safe_tmpdir 略過該候選 | engkit 不新增長路徑處理；以「mkdir 失敗略過」的既有行為測試 |
| P-8 | 相對路徑基準 | dwg `common.resolve`（S2 C-4）；scada 預設 CSV 以腳本資料夾為準；MEP `paths.output_root` 以專案根或 `MEP_OUTPUT_ROOT` 為準，且限制 run_id／檔名白名單、防 `..` 逸出 | 不新增 paths 版本（沿用 `config.resolve_path`）。scada 與 MEP 不在 S3 切換；MEP 的輸出沙箱屬其安全承諾，保留在原工具 |

## S4：exporters

| # | 項目 | 現況 | engkit 決策 |
|---|---|---|---|
| E-1 | 標準 CSV 寫出 | dwg 四處相同：`utf-8-sig`、`newline=""`、`DictWriter(extrasaction="ignore")`、先寫表頭（無資料也寫）、`\r\n`。差別只在是否先建上層資料夾：`analyze_dxf.write_csv`、`find_scada._write` 不建；`layerstd.write_csv`、`engineering_data.Store._csv` 建。`layerstd.write_csv` 參數順序為 `(path, fields, rows)` 且回傳路徑 | `exporters.write_csv(path, rows, fields, make_parents=False)`；四處切換，`layerstd` 與 `Store._csv` 保留原函式名作為薄包裝並傳 `make_parents=True` |
| E-2 | 不收 extrasaction 的 CSV | dwg `dwgdiff` 用 `DictWriter` 但**不**忽略多餘欄位（多出鍵會拋例外）；`textbatch`、`titleblock_batch`、`fontfix_batch` 以開著的檔案逐筆附加 | 不切換（語意不同，或是串流附加而非一次寫出） |
| E-3 | revit-crosscheck CSV | `csv.writer` 寫中文欄名、`utf-8-sig`、無 extrasaction 概念 | S8 再評估 |
| E-4 | 原子替換 | scada `replace_atomically`：同資料夾 `.<檔名>.tmp` → `os.replace`；任何失敗保留舊檔並刪暫存；例外往外拋。dwg `pipeline._publish` 是**多檔交易**（先搬舊檔到 staging/old、失敗全部還原） | `exporters.replace_atomically` 照 scada；dwg `_publish` 屬多檔交易，不收 |
| E-5 | HTML 報表 | scada 儀表板（`_table` 輔助、CSS 變數、深色模式）、dwg `layerstd.render_html`（卡片＋多表）、revit-cc `write_html`（f-string 整頁）、MEP `report.py` 各自獨立，共用部分只有 `html.escape` | **不統一樣板**：合併會改變輸出位元組，違反行為保持。計畫 S4「HTML 樣板參數化」不執行，記錄為決策 |
| E-6 | 缺 openpyxl | scada：印「`<檔名>: 保留舊檔：未安裝 openpyxl（不會自動安裝）`」、該檔計失敗、另一檔照常更新、exit 1；dwg：記 `SKIPPED_DEPENDENCY` | 照原行為（D-11）；engkit 不產生依賴訊息，`replace_atomically` 把 ImportError 原樣拋給呼叫端 |
| E-7 | JSON 寫出 | dwg `analyze_dxf`（`ensure_ascii=False`、含 `default`）、`pipeline`（無縮排）、`dwgdiff`（`indent=2`）；寫法各異且量少 | 不收 |

## S5：validators

| # | 項目 | 現況 | engkit 決策 |
|---|---|---|---|
| V-1 | 等級分類 | scada `validate_racks`：`錯誤`（缺欄、空編號、重複編號、非有限數字、尺寸非正、淨距為負、結構錯誤、同群組模型不一致、有模型缺關鍵字）→ exit 1；`警告`（備註含「待確認」、找不到模型且無快取、關鍵字未命中）不影響 exit | `validators.ERROR`／`WARNING`、`Issue`、`count_levels`、`exit_code` 照搬；各檢查規則與訊息留在工具內 |
| V-2 | 重複編號 | scada 以 `strip().casefold()` 比對（與 Revit 端 `build_families` 一致），空編號不列入 | `validators.duplicate_key`；revit-crosscheck 的 `normalize_key`（可忽略連字號）語意不同，不合併 |
| V-3 | 有限數字 | scada `_finite` = `float()` + `isfinite`：接受前後空白、`6e2`、`+45`、`1_000`、全形 `６００`；拒絕 `inf`、`nan`、`1e999`、中文數字 | `validators.parse_finite` 照搬，含底線與全形的接受行為（golden `numbers` 鎖定） |
| V-4 | dwg `layerstd` 嚴重度 | 英文 `error`／`warning`，只寫進報表，**不影響 exit code** | 不切換；`count_levels`／`exit_code` 以 `error_level` 參數支援其他詞彙，但 dwg 呼叫點沒有 exit 語意可對應 |
| V-5 | dwg 狀態詞彙 | `cross_reference.RESULTS`（八類）、`COMPLIANCE_STATUSES`（四態）、`analyze_excel.compare` 的 `MATCH_UNCERTAIN`／`ADDED`／`REMOVED`／`*_CHANGED`／`UNCHANGED`，皆為證據分類而非驗證錯誤 | 不併入 engkit、不改寫字串（CLAUDE.md 紅線 3） |
| V-6 | 其他工具 | revit-crosscheck：任何差異 exit 1、輸入錯誤 exit 2；MEP_tray `Finding.status` 為 `CLASH`／`FAIL`／`UNVERIFIED`／`PASS`（含中文標籤） | 只盤點；MEP 在 S6、revit-crosscheck 在 S8 再評估 |

## S6：geometry

| # | 項目 | 現況 | engkit 決策 |
|---|---|---|---|
| G-1 | MEP_tray 盒運算 | `geometry.py`：`Box`（frozen dataclass；`inflate`、`intersects` 嚴格不等式、`gap`、`center`）、`segment_box`（依段方向決定截面）、`dist`、`nearest_points`；單位**公尺**；只有 MEP 內部（clash、router、export_dxf、model、webui）使用 | 不搬（D-15） |
| G-2 | MEP_tray 結果指紋 | `versioning.code_sha256` 雜湊套件內所有影響結果的 `.py`（排除清單外一律納入，fail-safe）；`geometry.py` 在內。幾何搬到 engkit 後，engkit 的修改不會改變指紋，`engine_changed` 揭露會漏報 | 不搬即維持指紋語意；若日後要搬，須同時把 engkit 檔案納入雜湊（行為修正，獨立 Task） |
| G-3 | MEP_tray 座標系 | `export_revit.coordinate_system`：basis 座標 = origin + Rz(θ)·模型點（mm，逆時針為正），以 `+ 0.0` 消除 -0.0；`supports` 以 `(-sinθ, cosθ)` 求法向 | 不搬；唯一的使用者是 MEP 本身 |
| G-4 | scada 擺放 | `scada_racks.plan_group`：同房間並排 `x + k*(w + 200mm)`、無房間時沿 X 由原點排列（間距 1000mm）、偏移以 `XYZ.Add`、旋轉以 Revit `RotateElement`（以中心、逆時針）；尺寸乘 `MM = 1/304.8` 轉 Revit 內部英尺；只在 Revit/Dynamo 執行，原始碼內嵌於 `.dyn` | 不切換：Dynamo 端沒有 engkit，切換會新增執行期依賴且無法在本機測試；`report_racks.expected_room` 只輸出房間文字、不算座標 |
| G-5 | 單位 | MEP 公尺計算、DXF 輸出 ×1000；scada mm → 英尺 | 各工具自身換算維持；engkit 不提供換算 |

## S7：統一 CLI

| # | 項目 | 現況 | engkit 決策 |
|---|---|---|---|
| CLI-1 | 子命令實作方式 | 各工具各有入口腳本，且在 import 時就改 `sys.path`、重設 stdout 編碼 | `engkit.cli` 以子行程（`sys.executable`）執行原腳本，stdout／stderr／exit code 原樣轉出；不 import 工具模組，也不碰凍結模組 |
| CLI-2 | exit code | scada validate／report：0／1；dwg env_check：0／3；revit-crosscheck：0／1／2（2＝輸入錯誤） | 轉發子命令回傳工具自身 exit code（D-16）；engkit 自身的用法錯誤用 2（argparse 慣例），找不到工具腳本用 3 |
| CLI-3 | 子命令覆蓋 | scada 無環境檢查；dwg 的轉檔／分析由 GUI 與 `run.bat` 驅動，沒有單一輸入檔的驗證或報表入口；MEP_tray 無 CLI | 只接 `validate`／`report scada-racks` 與 `env-check dwg-batch-tool`；其餘組合 exit 2 並列出支援的子命令。revit-crosscheck 於 S8 決定 |
| CLI-4 | `hash` | 各工具沒有獨立的雜湊指令（dwg 在轉檔流程內做前後比對） | engkit 新增：`<sha256>  <路徑>`（同 sha256sum 格式），唯讀開檔；無法讀取的檔案印到 stderr 並繼續，最後 exit 1 |

## 追加：dwg 的 hashing／logs／config 切換（2026-12-17）

| # | 項目 | 現況 | engkit 決策 |
|---|---|---|---|
| H-7 | dwg `pipeline` 單行內嵌運算 | `file_id=hashlib.sha256(str(path).encode()).hexdigest()`、`parsed_at=datetime.now(timezone.utc).isoformat()`、錯誤行 `file=… stage=…` 都寫在同一個運算式裡 | 不切換：結果與 `sha256_text`／`utc_timestamp`／`format_error` 相同，改寫呼叫點只會增加風險。`evidence_schema` 的時間與 JSON 雜湊也不動（H-5） |
| C-8 | 找不到設定的例外型別 | dwg 原本拋一般 `FileNotFoundError`；engkit 拋子類別 `ConfigNotFoundError` | dwg 的 `common.load_config` 攔下後以相同訊息改拋一般 `FileNotFoundError`（`from None`），traceback 與 `type(e).__name__` 維持 `FileNotFoundError` |
