"""engkit.paths：對照 dwg_batch_tool convert_single（暫存資料夾）、convert_batch（ANSI 檢查、寫入權限）
與 pipeline（輸出樹排除）的行為。長路徑、鎖定、無權限以模擬條件測試，不用真實公司檔。"""
from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path

import pytest

from engkit import paths

NO_SAFE_TMP = "no script-safe temp folder (ASCII, no spaces) available"


# ---------- 輸出樹 ----------

def test_is_within(project_tmp: Path) -> None:
    out = project_tmp / "out"
    assert paths.is_within(out, out)
    assert paths.is_within(out / "a" / "b.csv", out)
    assert not paths.is_within(project_tmp / "outside.csv", out)
    assert not paths.is_within(project_tmp / "out2" / "x", out)  # 前綴相同但不是子路徑


@pytest.mark.skipif(sys.platform != "win32", reason="Windows 路徑不分大小寫")
def test_is_within_ignores_case_on_windows(project_tmp: Path) -> None:
    assert paths.is_within(Path(str(project_tmp / "OUT" / "x").upper()), project_tmp / "out")


def test_output_inside_input_is_allowed(project_tmp: Path) -> None:
    inp = project_tmp / "in"
    paths.ensure_output_outside_inputs(inp / "output", [inp])


@pytest.mark.parametrize("layout", ["equal", "input_inside_output"])
def test_input_equal_or_inside_output_is_rejected(project_tmp: Path, layout: str) -> None:
    out = project_tmp / "out"
    inp = out if layout == "equal" else out / "in"
    with pytest.raises(ValueError, match="^Output must not contain the input folder or equal a selected input$"):
        paths.ensure_output_outside_inputs(out, [project_tmp / "other", inp])


def test_exclude_output_tree_while_scanning(project_tmp: Path) -> None:
    inp = project_tmp / "in"
    out = inp / "output"
    (out / "excel").mkdir(parents=True)
    (inp / "中文 子資料夾").mkdir()
    keep = [inp / "a.dxf", inp / "中文 子資料夾" / "b.csv"]
    for p in [*keep, out / "excel" / "stale.csv"]:
        p.write_text("x", encoding="utf-8")
    found = sorted(p for p in inp.rglob("*") if p.is_file() and not paths.is_within(p, out))
    assert found == sorted(keep)


# ---------- ASCII／腳本安全 ----------

@pytest.mark.parametrize(("value", "expected"), [
    ("C:/out/logs/tmp", True),
    ("C:/out logs/tmp", False),
    ("C:/輸出/tmp", False),
])
def test_is_script_safe(value: str, expected: bool) -> None:
    assert paths.is_script_safe(value) is expected


def test_is_ansi_representable() -> None:
    assert paths.is_ansi_representable("D:/drawings/a b.dwg")
    assert not paths.is_ansi_representable('D:/a"b.dwg')
    assert not paths.is_ansi_representable("D:/🙂.dwg")


@pytest.mark.skipif(sys.platform != "win32", reason="mbcs 只存在於 Windows")
def test_is_ansi_representable_follows_system_code_page() -> None:
    text = "D:/圖說/平面.dwg"
    roundtrip = text.encode("mbcs", errors="replace").decode("mbcs") == text
    assert paths.is_ansi_representable(text) is roundtrip


def test_short_path_falls_back_to_input_when_unavailable(project_tmp: Path) -> None:
    missing = project_tmp / "不存在 的資料夾"
    assert paths.short_path(missing) == str(missing)


# ---------- 暫存資料夾優先序 ----------

def _token(logs: Path) -> str:
    return hashlib.sha256(str(Path(logs).resolve()).encode()).hexdigest()[:16]


def test_tmpdir_prefers_logs_tmp(project_tmp: Path) -> None:
    logs = project_tmp / "output" / "logs"
    assert paths.safe_tmpdir(logs) == logs / "tmp"
    assert (logs / "tmp").is_dir()


def test_tmpdir_uses_short_path_of_logs_tmp(project_tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    logs = project_tmp / "輸出 資料夾" / "logs"
    alias = project_tmp / "OUTPUT~1"
    alias.mkdir()
    monkeypatch.setattr(paths, "short_path", lambda p: str(alias) if Path(p) == logs / "tmp" else str(p))
    assert paths.safe_tmpdir(logs, temp_root=project_tmp / "temp", public_root=project_tmp / "pub") == alias


def test_tmpdir_falls_back_to_temp_then_public(project_tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "short_path", str)  # 模擬磁碟未啟用 8.3 短路徑
    logs = project_tmp / "輸出 資料夾" / "logs"
    temp_root = project_tmp / "temp"
    got = paths.safe_tmpdir(logs, temp_root=temp_root, public_root=project_tmp / "pub")
    assert got == temp_root / paths.TEMP_APP_NAME / _token(logs)

    bad_temp = project_tmp / "temp 有空白"
    public = project_tmp / "pub"
    got = paths.safe_tmpdir(logs, temp_root=bad_temp, public_root=public)
    assert got == public / paths.TEMP_APP_NAME / _token(logs)


def test_tmpdir_skips_candidate_that_cannot_be_created(project_tmp: Path) -> None:
    """模擬長路徑／鎖定：logs 位於一般檔案底下，mkdir 失敗時改用下一個候選。"""
    blocker = project_tmp / "blocker"
    blocker.write_text("x", encoding="utf-8")
    logs = blocker / "logs"
    temp_root = project_tmp / "temp"
    assert paths.safe_tmpdir(logs, temp_root=temp_root) == temp_root / paths.TEMP_APP_NAME / _token(logs)


def test_tmpdir_skips_unwritable_candidate(project_tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    logs = project_tmp / "logs"
    real_access = os.access
    monkeypatch.setattr(paths.os, "access", lambda p, mode: Path(p) != logs / "tmp" and real_access(p, mode))
    temp_root = project_tmp / "temp"
    assert paths.safe_tmpdir(logs, temp_root=temp_root) == temp_root / paths.TEMP_APP_NAME / _token(logs)


def test_tmpdir_raises_when_no_candidate_is_safe(project_tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "short_path", str)
    root = project_tmp / "全部 不安全"
    with pytest.raises(OSError, match="^" + re.escape(NO_SAFE_TMP) + "$"):
        paths.safe_tmpdir(root / "logs", temp_root=root / "t", public_root=root / "p")


def test_tmpdir_default_roots(monkeypatch: pytest.MonkeyPatch, project_tmp: Path) -> None:
    """未指定時：%TEMP%（tempfile.gettempdir）與 %PUBLIC%（預設 C:\\Users\\Public）。"""
    monkeypatch.setattr(paths.tempfile, "gettempdir", lambda: str(project_tmp / "systemp"))
    monkeypatch.setenv("PUBLIC", str(project_tmp / "public"))
    monkeypatch.setattr(paths, "short_path", str)
    logs = project_tmp / "中文" / "logs"
    assert paths.safe_tmpdir(logs) == project_tmp / "systemp" / paths.TEMP_APP_NAME / _token(logs)


# ---------- 寫入權限 ----------

def test_require_writable(project_tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paths.require_writable(project_tmp)
    monkeypatch.setattr(paths.os, "access", lambda p, mode: False)
    with pytest.raises(PermissionError, match="^no write permission: "):
        paths.require_writable(project_tmp / "唯讀")
