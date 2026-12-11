"""engkit.logs：對照 dwg_batch_tool common.log_error／decode_console 與 scada 的主控台設定（SEMANTIC_DIFFS L-1～L-4）。"""
from __future__ import annotations

import datetime
import io
import re
import sys
from pathlib import Path

import pytest

from engkit import logs


def test_log_error_line_format_and_append(project_tmp: Path) -> None:
    log_dir = project_tmp / "output" / "logs"
    t = datetime.datetime(2026, 12, 11, 9, 5, 7, 999)
    path = logs.log_error(log_dir, "a.dwg -> FAILED rc=1 逾時", now=t)
    logs.log_error(log_dir, "第二行", now=t)
    assert path == log_dir / "errors.log"
    assert path.read_text(encoding="utf-8") == (
        "[2026-12-11T09:05:07] a.dwg -> FAILED rc=1 逾時\n"
        "[2026-12-11T09:05:07] 第二行\n")


def test_log_error_default_time_is_local_seconds(project_tmp: Path) -> None:
    path = logs.log_error(project_tmp, "x")
    assert re.fullmatch(r"\[\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\] x\n", path.read_text(encoding="utf-8"))


def test_format_error_matches_dwg_pipeline_fields() -> None:
    """file／stage／exception type／message 四欄，與 dwg pipeline.py 的寫法逐字相同。"""
    exc = ValueError("bad header")
    assert logs.format_error(Path("D:/in/a.xlsx"), "EXCEL", exc) == \
        f"file={Path('D:/in/a.xlsx')} stage=EXCEL ValueError: bad header"


def test_batch_continues_after_single_failure(project_tmp: Path) -> None:
    """單一項目失敗記錄後繼續：每次 log_error 只附加一行，不影響後續項目。"""
    done = []
    for name in ("a", "b", "c"):
        try:
            if name == "b":
                raise OSError("locked")
            done.append(name)
        except OSError as exc:
            logs.log_error(project_tmp, logs.format_error(name, "convert", exc))
    assert done == ["a", "c"]
    assert (project_tmp / "errors.log").read_text(encoding="utf-8").count("\n") == 1


@pytest.mark.parametrize(("data", "expected"), [
    ("命令: SAVEAS".encode("utf-16"), "命令: SAVEAS"),                # BOM
    ("Command: QUIT".encode("utf-16-le"), "Command: QUIT"),           # 無 BOM，含 \x00
    ("一般 UTF-8".encode("utf-8"), "一般 UTF-8"),
    (b"", ""),
])
def test_decode_console(data: bytes, expected: str) -> None:
    assert logs.decode_console(data) == expected


@pytest.mark.skipif(sys.platform != "win32", reason="mbcs 只存在於 Windows")
def test_decode_console_falls_back_to_mbcs() -> None:
    raw = "中文".encode("mbcs")
    assert logs.decode_console(raw) == raw.decode("mbcs")


def test_safe_console_output_sets_backslashreplace() -> None:
    stream = io.TextIOWrapper(io.BytesIO(), encoding="cp950")
    logs.safe_console_output(stream)
    stream.write("無法編碼的字 🙂\n")
    stream.flush()
    assert stream.errors == "backslashreplace"
    assert b"\\U0001f642" in stream.buffer.getvalue()  # type: ignore[attr-defined]


def test_safe_console_output_ignores_streams_without_reconfigure() -> None:
    logs.safe_console_output(io.StringIO())
