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
