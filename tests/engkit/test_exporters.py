"""engkit.exporters：對照 dwg_batch_tool 四個 CSV 寫入函式與 scada report_racks.replace_atomically（SEMANTIC_DIFFS E-1～E-7）。"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from engkit import exporters

FIELDS = ["file", "layer", "數量"]


def test_empty_rows_still_write_header(project_tmp: Path) -> None:
    path = exporters.write_csv(project_tmp / "empty.csv", [], FIELDS)
    assert path.read_bytes() == b"\xef\xbb\xbf" + "file,layer,數量\r\n".encode("utf-8")


def test_rows_are_written_in_order_and_extra_keys_ignored(project_tmp: Path) -> None:
    rows: list[dict[str, object]] = [{"file": "a.dxf", "layer": "0", "數量": 3, "extra": "x"},
            {"file": "b.dxf", "layer": "牆, 外", "數量": None}]
    path = exporters.write_csv(project_tmp / "rows.csv", rows, FIELDS)
    assert path.read_bytes().decode("utf-8-sig") == 'file,layer,數量\r\na.dxf,0,3\r\nb.dxf,"牆, 外",\r\n'


def test_rows_may_be_a_generator(project_tmp: Path) -> None:
    path = exporters.write_csv(project_tmp / "gen.csv", ({"file": str(i)} for i in range(3)), ["file"])
    assert path.read_text(encoding="utf-8-sig").splitlines() == ["file", "0", "1", "2"]


def test_missing_parent_raises_unless_make_parents(project_tmp: Path) -> None:
    target = project_tmp / "新資料夾" / "out.csv"
    with pytest.raises(FileNotFoundError):
        exporters.write_csv(target, [], FIELDS)
    assert exporters.write_csv(target, [], FIELDS, make_parents=True) == target
    assert target.is_file()


def test_write_csv_overwrites_existing_file(project_tmp: Path) -> None:
    target = project_tmp / "o.csv"
    target.write_text("old", encoding="utf-8")
    exporters.write_csv(target, [], ["x"])
    assert target.read_bytes() == b"\xef\xbb\xbfx\r\n"


# ---------- 覆寫失敗保留舊版 ----------

def test_replace_atomically_writes_via_hidden_tmp(project_tmp: Path) -> None:
    target = project_tmp / "SCADA_儀表板.html"
    seen: list[Path] = []

    def write(tmp: str) -> None:
        seen.append(Path(tmp))
        Path(tmp).write_text("new", encoding="utf-8")

    exporters.replace_atomically(target, write)
    assert seen == [project_tmp / ".SCADA_儀表板.html.tmp"]
    assert target.read_text(encoding="utf-8") == "new"
    assert not seen[0].exists()


def test_failed_writer_keeps_old_file_and_removes_tmp(project_tmp: Path) -> None:
    target = project_tmp / "r.xlsx"
    target.write_bytes(b"OLD")

    def broken(tmp: str) -> None:
        Path(tmp).write_bytes(b"partial")
        raise ImportError("No module named 'openpyxl'")

    with pytest.raises(ImportError):
        exporters.replace_atomically(target, broken)
    assert target.read_bytes() == b"OLD"
    assert not (project_tmp / ".r.xlsx.tmp").exists()


def test_failed_replace_keeps_old_file(project_tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """模擬舊檔被鎖定（Excel 開著）：os.replace 失敗時舊檔不動、暫存檔刪除。"""
    target = project_tmp / "r.xlsx"
    target.write_bytes(b"OLD")

    def locked(src: str, dst: str) -> None:
        raise PermissionError(13, "locked", dst)

    monkeypatch.setattr(os, "replace", locked)
    with pytest.raises(PermissionError):
        exporters.replace_atomically(target, lambda tmp: Path(tmp).write_bytes(b"NEW"))
    monkeypatch.undo()
    assert target.read_bytes() == b"OLD"
    assert not (project_tmp / ".r.xlsx.tmp").exists()


def test_writer_that_creates_no_tmp_raises(project_tmp: Path) -> None:
    """writer 沒建立暫存檔時 os.replace 失敗，原行為是拋出 FileNotFoundError。"""
    with pytest.raises(FileNotFoundError):
        exporters.replace_atomically(project_tmp / "x.html", lambda tmp: None)
    assert not os.path.exists(project_tmp / "x.html")
