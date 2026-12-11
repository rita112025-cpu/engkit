"""errors.log 寫入、錯誤訊息格式、accoreconsole 輸出解碼與主控台輸出設定。

行為來源：dwg_batch_tool ``common.log_error`` / ``decode_console``、``pipeline.py`` 的錯誤行格式；
scada-rack-dynamo 入口的 ``sys.stdout.reconfigure``。差異見 docs/SEMANTIC_DIFFS.md L-1～L-4。
呈現方式（GUI 對話框、CLI 列印）由呼叫端決定，本模組只負責寫入與格式。
"""
from __future__ import annotations

import datetime
import os
from pathlib import Path
from typing import TextIO

ERRORS_LOG = "errors.log"

StrPath = str | os.PathLike[str]


def log_error(log_dir: StrPath, message: str, now: datetime.datetime | None = None) -> Path:
    """在 ``log_dir/errors.log`` 附加一行 ``[本機時間到秒] 訊息``。

    資料夾不存在時自動建立。單一項目失敗只附加一行，呼叫端可繼續批次。

    Args:
        log_dir: 日誌資料夾（例如 ``<output_dir>/logs``）。
        message: 訊息本文；四欄位格式可用 :func:`format_error` 產生。
        now: 指定時間（測試用）；省略時取目前本機時間。

    Returns:
        errors.log 的路徑。

    Raises:
        OSError: 無法建立資料夾或寫入。
    """
    folder = Path(log_dir)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = (now if now is not None else datetime.datetime.now()).isoformat(timespec="seconds")
    path = folder / ERRORS_LOG
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(f"[{stamp}] {message}\n")
    return path


def format_error(file: object, stage: str, exc: BaseException) -> str:
    """產生 ``file=<檔案> stage=<階段> <例外型別>: <訊息>``（與 dwg pipeline.py 逐字相同）。"""
    return f"file={file} stage={stage} {type(exc).__name__}: {exc}"


def decode_console(data: bytes) -> str:
    """解碼 accoreconsole 的輸出。

    重新導向時 accoreconsole 寫 UTF-16（含 BOM）；順序為 BOM → UTF-16、
    前 200 位元組含 ``\\x00`` → UTF-16-LE、再試 UTF-8、``mbcs``，最後以 UTF-8 取代無法解碼的字元。

    Raises:
        LookupError: 非 Windows 平台走到 ``mbcs`` 步驟時（原行為保留）。
    """
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    if b"\x00" in data[:200]:
        return data.decode("utf-16-le", errors="replace")
    for enc in ("utf-8", "mbcs"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def safe_console_output(stream: TextIO) -> None:
    """讓主控台遇到無法編碼的字元時改印跳脫序列而不崩潰（例如 cp950 主控台）。

    不支援 ``reconfigure`` 的串流（如 ``io.StringIO``）不做任何事。
    """
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(errors="backslashreplace")
