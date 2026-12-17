# 決策紀錄

狀態：**已定**＝依 CLAUDE.md 或事實可直接決定；**待確認**＝需使用者拍板，確認前照「暫行做法」執行。

## D-01 型別檢查工具：mypy --strict（已定）
- 理由：CLAUDE.md 第 7 節列 mypy 為首選；四個工具都沒有 pyright 設定；pyright 需要 Node，mypy 可直接放進 `.[dev]`。
- 範圍：`python -m mypy src --strict` 零錯誤；`tests/` 不強制 strict（parity 測試大量呼叫原工具腳本）。

## D-02 工具納入方式：git archive（已定，2026-12-11 使用者確認）
- S0–S1 期間不複製，parity 測試以 `tests/parity/sources.py` 唯讀讀取原位置。解析順序：環境變數 `ENGKIT_SRC_<TOOL>` → `tools/<tool>/` → 同層原 repo。找不到就 skip 並標「待補」。（同層退回已於 D-19 移除。）
- S2 起：以 `git archive HEAD` 匯出**已提交**內容到 `tools/<tool>/`（scada 用 `HEAD:SCADA機櫃`），各自的 `SOURCE.md` 記下來源 repo 與 commit。四個工具一次匯入（dwg 235、MEP 104、revit-cc 20、scada 26 個檔）。理由：
  - 不帶入未提交修改（dwg_batch_tool、MEP_tray 目前都有）、`venv/`、`.claude/worktrees/`、輸出資料夾與 `config.json`；
  - 切換時要改原工具程式（改呼叫 engkit），不應直接改原 repo。
- 替代方案：git subtree（保留歷史，但體積大）；git submodule（無法在 engkit 內修改）。

## D-03 scada-rack-dynamo 的來源（已定）
- 採 `D:\github\dynamo-main\SCADA機櫃`（`eedbad7`，2026-11-24），不採 `D:\github\dynamo`（`75f2daf`，2026-11-18，較舊）。兩者同一個 remote（`rita112025-cpu/dynamo`）。

## D-04 golden 快照格式（已定）
- 位置：`tests/parity/golden/<tool>/<name>.json`；UTF-8、縮排 2、`sort_keys`、保留中文。
- 內容：`exit_code`、`stdout`／`stderr`（逐行）、之後的報表類快照加 `files`（CSV 逐列、Excel 比儲存格值不比二進位）。
- 環境相關字串（暫存路徑，含 repr 形式的雙反斜線）以 `<TMP>` 取代。
- 原腳本以子行程執行，強制 `PYTHONIOENCODING=utf-8`，避免 cp950 主控台影響內容。
- 更新快照只能明確執行 `pytest tests/parity --update-golden`（或 `ENGKIT_UPDATE_GOLDEN=1`）；快照不存在時測試失敗，不自動建立。
- 輸入先複製到暫存資料夾再執行，讓相對模型路徑與房間快取不受原工具資料夾影響。

## D-05 revit-crosscheck 待補清單（已定）
- 原碼已在 `D:\github\revit-crosscheck`，盤點完成，不再整體標「待補」。
- 仍待補：golden 快照（排在 S8）；exit code 2 與 engkit 0／1／3 契約的對應（見 TOOL_INVENTORY 6.4）。S8 已結：golden 2 組，exit 2 照原行為（D-17）。

## D-06 契約不一致的處理方式（待確認）
- TOOL_INVENTORY 第 6 節列出 10 項 CLAUDE.md 契約與原碼不一致之處。依「行為保持」原則，暫以**原碼實際行為**為準，CLAUDE.md 的描述視為待更正；每項在該模組的 Task 開始時寫入 `SEMANTIC_DIFFS.md` 並決定參數化方式。
- 其中 6.7（MEP_tray 使用 ODA）需使用者確認紅線是否適用於 MEP_tray。

## D-07 工具腳本如何匯入 engkit（已定，S2）
- `tools/scada_rack_dynamo/engkit_bootstrap.py`：已安裝 engkit 就直接用；沒安裝時把 `<engkit>/src` 加進 `sys.path`。
- 理由：原入口 `python validate_racks.py` 要在未安裝 engkit 的 Python 上照常執行（已用系統 Python 驗證）。
- Revit／Dynamo 內嵌程式（`scada_racks.py`）不匯入 engkit；S6 處理時另行決定。

## D-08 compat.py 延後建立（已定，S2）
- scada 被切換的部分原本是入口內兩行 inline 程式，沒有舊函式名要保留，所以 S2 不需要轉發層。
- `compat.py` 在 S3 切換 dwg_batch_tool 時建立（`common.log_error`、`convert_single.sha256` 等舊名轉發）。

## D-09 dwg_batch_tool 匯入 engkit 的方式（已定，S3）
- `tools/dwg_batch_tool/scripts/engkit_bootstrap.py`，同 D-07（退回 `<engkit>/src`）。
- `compat.py` 本次建立：`convert_single` 改為 `from engkit.compat import _short_path, _script_safe, safe_tmpdir`，`convert_batch` 改為 `from engkit.compat import _ansi_ok`；其他模組（fontfix_batch、layerbatch、textbatch、proxybatch、titleblock_batch）照舊 `from convert_single import safe_tmpdir`，不必修改。
- 範圍只限 paths；dwg 的 hashing／logs／config 雖已有 engkit API，切換另排（一個模組×一個工具一組 commit）。

## D-10 parity 測試的執行環境（已定，S3）
- engkit `.venv` 安裝 `.[dev,scada,dwg,pdf,ifc]`，與 dwg_batch_tool 原環境的套件一致，`pytest tools\dwg_batch_tool\tests` 可直接在 engkit `.venv` 跑。
- `tools/dwg_batch_tool` 沒有 `config.json`（不進版控），accoreconsole 測試因此 skip（26 個），這是預期的「無 AutoCAD 環境」基線。

## D-11 缺 openpyxl 時的訊息照原行為（已定，2026-12-11 使用者確認）
- scada `report_racks.py` 照舊印「保留舊檔：未安裝 openpyxl（不會自動安裝）」，不改成 `SKIPPED_DEPENDENCY`；dwg 照舊記 `SKIPPED_DEPENDENCY`。
- CLAUDE.md 第 3 節 exporters 的描述已改成符合現況。

## D-12 S4 不做 HTML 樣板統一（已定，S4）
- 四個工具的 HTML 版型、CSS 與組字方式都不同，共用部分只有 `html.escape`；統一樣板會改變輸出，違反行為保持。
- 計畫 S4 步驟 2 的「HTML 樣板參數化（儀表板、layer_check 兩種版型）」改為只記錄（SEMANTIC_DIFFS E-5）；若日後要統一，屬行為修正，需獨立 Task。

## D-13 S5 只切換 scada，dwg 資料檢查不切換（已定，S5）
- 計畫 S5 要求切換「dwg 的 BOQ／CAD 資料檢查呼叫點」；盤點後 dwg 沒有「錯誤 exit 1／警告不影響 exit」的驗證器：`layerstd` 嚴重度不影響 exit，`cross_reference`、`analyze_excel` 的狀態值是證據分類。硬套 engkit 會改寫語意或固定詞彙，故不切換（SEMANTIC_DIFFS V-4、V-5）。
- dwg 固定詞彙在 engkit 中沒有任何同義值；engkit 測試只斷言 scada 詞彙逐字保留。

## D-14 ODA 紅線適用 MEP_tray（已定，2026-12-17 使用者確認）
- CLAUDE.md 第 4 節第 6 條「不使用 ODA」適用四個工具，含 MEP_tray。
- MEP_tray `export_dxf.find_oda`／`to_dwg`（偵測到 ODA File Converter 才轉 DWG）是原工具既有行為，留在原工具、不進 engkit；engkit 不得引用或包裝。

## D-15 S6 不建立 engkit.geometry、不切換任何工具（已定，2026-12-17 使用者確認）
- 盤點結果：四工具間沒有共用的幾何運算（SEMANTIC_DIFFS G-1～G-5）。
- MEP_tray 的幾何只有自己使用；搬到 engkit 會讓 `engine.code_sha256` 漏算影響結果的程式（G-2）。
- scada `scada_racks.py` 的偏移／旋轉是 Revit API 呼叫，只在 Dynamo 執行，切換會新增執行期依賴（G-4）。
- 計畫 S6 的三個 commit（geometry 模組、MEP 切換、scada 切換）都不執行；S6 只留文件。

## D-16 統一 CLI 轉發工具原腳本並回傳其 exit code（已定，S7）
- `validate`／`report`／`env-check` 以子行程執行工具原腳本，輸出與 exit code 原樣轉出；parity 測試（`tests/parity/test_cli_forwarding.py`）逐行比對直接執行與經 CLI 執行的結果。
- 原入口全部保留、行為不變；計畫 S7 第 3 步「原入口轉發 engkit」改為反方向（engkit 轉發原入口），因為原入口已經是工具行為的定義，反向轉發才不會改動工具。
- engkit 自身錯誤：用法錯誤 2、找不到工具腳本 3。revit-crosscheck 的 exit 2（輸入錯誤）屬工具自身語意，接入時照原樣轉出，是否改成 1 或 3 於 S8 再定。
- `engkit.exe` 需重新 `pip install -e .` 才會產生；在那之前用 `python -m engkit`。
- 測試期間發現：dwg `config.example.json` 的 `output_dir` 指向 `D:/drawings/output`，env_check 失敗時 `log_error` 會寫到 repo 外。parity 測試改用暫存的 `config.json`，並已刪除測試誤建的 `D:\drawings\output`（只含測試寫入的 errors.log）。

## D-17 revit-crosscheck 不切換、不接入統一 CLI（已定，S8）
- `requires-python >=3.9`，依賴 engkit（3.10+）會提高其最低 Python 版本，屬行為變更。
- 可重疊處都很小或語意不同：`report.write_csv` 用 `csv.writer` 與中文表頭（E-3）、`normalize_key` 可忽略連字號（V-2）、`parse_number` 以正規式擷取數字（不同於 `parse_finite`）、`load_config` 檢查必填鍵（不屬 config）。
- 命令列是 `--model`／`--docs`（多份）／`--config`／`--out`，不符合 `engkit validate|report <tool> <input>` 的形狀；硬接需新增 CLI 形式。exit 2（設定或檔案錯誤）因此不需對應。
- 以 golden（`tests/parity/golden/revit_crosscheck/`，從原 repo 產生）鎖定原行為，結束 D-05 的待補項。

## D-18 dwg 範本的 output_dir 改為相對路徑（已定，2026-12-17 使用者要求）
- `tools/dwg_batch_tool/config.example.json` 的 `output_dir` 由 `D:/drawings/output` 改為 `output`，解析為 `tools/dwg_batch_tool/output`（工具 `.gitignore` 已排除 `output/`）。
- 原因：沒有 `config.json` 時，env_check 失敗、GUI 與批次輸出都會寫到 repo 外（S7 曾因此在測試中誤建 `D:\drawings\output`）。
- 這是行為修正，以獨立的 `fix(dwg-batch-tool)` commit 提交，不與搬移混在一起。`input_dir` 只讀，維持 `D:/drawings/input`。已有 `config.json` 的電腦不受影響。

## D-19 遺留項結案（已定，2026-12-17 使用者確認）
- errors.log 四欄位：維持現狀，只有 dwg pipeline 使用 `format_error`；其他呼叫點的訊息不改。CLAUDE.md 第 2、3 節的 logs 描述改成符合現況。
- 數字解析：`parse_finite` 維持接受底線（`1_000`）與全形數字（V-3）。
- scada DynamoSyncTest：先不動；要決定以哪一邊為準並在 Revit／Dynamo 實跑驗收，不在本機處理。
- parity 原始碼解析：移除同層原 repo 的過渡期退回（結束 D-02 的過渡安排）；`ENGKIT_SRC_<TOOL>` 有設就只用它，路徑不存在直接報錯，避免產生 golden 時默默改用 `tools/`。
- dwg pipeline golden 移除 `python` 欄位（只是執行環境資訊）；從原 repo 重新產生，差異只有這一行。
