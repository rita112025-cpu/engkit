"""路徑規則：輸出樹判斷、ASCII 暫存資料夾、ANSI 可表示性與寫入權限。

行為來源：dwg_batch_tool ``convert_single._short_path`` / ``_script_safe`` / ``safe_tmpdir``、
``convert_batch._ansi_ok`` 與寫入權限檢查、``pipeline.run_multiformat`` 的輸出樹判斷。
差異見 docs/SEMANTIC_DIFFS.md P-1～P-8。相對路徑基準見 :func:`engkit.config.resolve_path`。
"""
from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Iterable
from pathlib import Path

TEMP_APP_NAME = "dwg_batch_tool"
"""%TEMP% 與 %PUBLIC% 下的暫存子資料夾名稱（沿用 dwg_batch_tool）。"""

OUTPUT_CONTAINS_INPUT = "Output must not contain the input folder or equal a selected input"
NO_SAFE_TMPDIR = "no script-safe temp folder (ASCII, no spaces) available"

StrPath = str | os.PathLike[str]


def is_within(path: Path, parent: Path) -> bool:
    """``path`` 等於 ``parent`` 或位於其下。不做 resolve，由呼叫端決定是否先解析。"""
    return path == parent or path.is_relative_to(parent)


def ensure_output_outside_inputs(output: Path, inputs: Iterable[Path]) -> None:
    """拒絕「輸入等於輸出」或「輸入位於輸出之內」；輸出位於輸入之內是允許的（之後以 :func:`is_within` 排除輸出樹）。

    Raises:
        ValueError: 訊息固定為 :data:`OUTPUT_CONTAINS_INPUT`。
    """
    if any(is_within(p, output) for p in inputs):
        raise ValueError(OUTPUT_CONTAINS_INPUT)


def short_path(path: StrPath) -> str:
    """回傳 Windows 8.3 短路徑（可去除空白與非 ASCII）；取不到（路徑不存在、非 Windows、磁碟停用 8.3）時回傳原字串。"""
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(1024)
        windll = getattr(ctypes, "windll")  # 只在 Windows 存在；其他平台在此拋 AttributeError
        n = windll.kernel32.GetShortPathNameW(str(path), buf, 1024)
        return buf.value if n else str(path)
    except Exception:  # noqa: BLE001  原行為：任何失敗都退回原路徑
        return str(path)


def is_script_safe(path: StrPath) -> bool:
    """路徑全為 ASCII 且不含空白（accoreconsole 腳本以 ANSI 讀取、SAVEAS 以空白分隔）。"""
    s = str(path)
    return s.isascii() and " " not in s


def is_ansi_representable(text: str) -> bool:
    """字串能以系統 ANSI 字碼頁（``mbcs``）往返且不含雙引號。非 Windows 一律 False。"""
    try:
        return text.encode("mbcs").decode("mbcs") == text and '"' not in text
    except Exception:  # noqa: BLE001  原行為：編碼失敗或無 mbcs 皆視為不可表示
        return False


def safe_tmpdir(logs: StrPath, app_name: str = TEMP_APP_NAME,
                temp_root: StrPath | None = None, public_root: StrPath | None = None) -> Path:
    """回傳一個腳本安全（ASCII、無空白、可寫）的暫存資料夾。

    候選依序為 ``logs/tmp``、``<temp_root>/<app_name>/<token>``、``<public_root>/<app_name>/<token>``；
    每個候選先建立，再依序試原路徑與其 8.3 短路徑。``token`` 為 ``logs`` 解析後路徑的 SHA-256 前 16 碼。
    建立失敗（長路徑、鎖定、無權限）或不可寫的候選直接略過。

    Args:
        logs: 日誌資料夾（通常為 ``<output_dir>/logs``）。
        app_name: 暫存子資料夾名稱。
        temp_root: 預設 ``tempfile.gettempdir()``（%TEMP%）。
        public_root: 預設環境變數 ``PUBLIC``，沒有時 ``C:\\Users\\Public``。

    Raises:
        OSError: 所有候選都不可用，訊息為 :data:`NO_SAFE_TMPDIR`。
    """
    logs_path = Path(logs)
    token = hashlib.sha256(str(logs_path.resolve()).encode()).hexdigest()[:16]
    temp = Path(temp_root) if temp_root is not None else Path(tempfile.gettempdir())
    public = Path(public_root) if public_root is not None else Path(os.environ.get("PUBLIC", r"C:\Users\Public"))
    candidates = [logs_path / "tmp", temp / app_name / token, public / app_name / token]
    for candidate in candidates:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
        except OSError:
            continue
        for form in (candidate, Path(short_path(candidate))):
            if is_script_safe(form) and os.access(form, os.W_OK):
                return form
    raise OSError(NO_SAFE_TMPDIR)


def require_writable(folder: StrPath) -> None:
    """確認資料夾可寫。

    Raises:
        PermissionError: ``no write permission: <folder>``（與 dwg convert_batch 相同）。
    """
    if not os.access(folder, os.W_OK):
        raise PermissionError(f"no write permission: {folder}")
