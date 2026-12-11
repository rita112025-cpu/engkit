"""scada-rack-dynamo ``report_racks.py`` 的 golden 快照（S2）。

Excel 比對儲存格值與紅底儲存格位置（不比二進位）；HTML 以 ``><`` 拆行後逐行比對。
產生時間（``%Y-%m-%d %H:%M``）換成 ``<GENERATED>``。缺 openpyxl 以 PYTHONPATH 放一個會拋 ImportError 的假套件模擬。
"""
from __future__ import annotations

import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from golden import normalize, run_script
from scada_inputs import prepare

openpyxl = pytest.importorskip("openpyxl")

TOOL = "scada_rack_dynamo"
XLSX = "SCADA_設備清冊.xlsx"
HTML = "SCADA_儀表板.html"
GENERATED = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}(?!:)")

CASES = [
    # (快照名, 輸入, 額外參數, 模擬缺 openpyxl)
    ("sow_v6", "SCADA_Racks_SoW_V6.csv", [], False),
    ("synthetic_errors", "synthetic_errors.csv", [], False),
    ("synthetic_errors_force", "synthetic_errors.csv", ["--force"], False),
    ("sow_v6_no_openpyxl", "SCADA_Racks_SoW_V6.csv", [], True),
    ("empty_rows", "empty_rows.csv", [], False),
    ("room_cache", "room_cache.csv", [], False),
    ("numbers", "numbers.csv", ["--force"], False),
    ("locked_xlsx", "SCADA_Racks_SoW_V6.csv", [], False),
]
LOCKED_OLD = b"OLD WORKBOOK"
# Windows 的錯誤訊息隨系統語系不同，只保留例外型別
OS_MESSAGE = re.compile(r"(保留舊檔：[A-Za-z]+Error): .*$")


def _xlsx_snapshot(path: Path) -> dict[str, Any]:
    wb = openpyxl.load_workbook(path)
    sheets: dict[str, Any] = {}
    for ws in wb.worksheets:
        rows = [[_cell(v) for v in row] for row in ws.iter_rows(values_only=True)]
        red = [c.coordinate for row in ws.iter_rows() for c in row
               if c.fill is not None and c.fill.fgColor is not None and c.fill.fgColor.rgb == "00F4CCCC"]
        sheets[ws.title] = {"rows": rows, "red_cells": red, "freeze_panes": ws.freeze_panes,
                            "auto_filter": ws.auto_filter.ref}
    return sheets


def _cell(value: Any) -> Any:
    if isinstance(value, str):
        return GENERATED.sub("<GENERATED>", value)
    return value


@pytest.mark.parametrize(("name", "input_name", "extra", "no_openpyxl"), CASES, ids=[c[0] for c in CASES])
def test_report_racks_matches_golden(name: str, input_name: str, extra: list[str], no_openpyxl: bool,
                                     tmp_path: Path, inputs_dir: Path, source_dir: Callable[[str], Path],
                                     golden: Callable[[str, str, Any], None]) -> None:
    script = source_dir(TOOL) / "report_racks.py"
    work = tmp_path / "work"
    out = tmp_path / "報表 輸出"
    work.mkdir()
    csv_path = work / input_name
    shutil.copyfile(inputs_dir / TOOL / input_name, csv_path)
    prepare(input_name, work)
    env: dict[str, str] = {}
    if no_openpyxl:
        fake = tmp_path / "fake_site" / "openpyxl"
        fake.mkdir(parents=True)
        (fake / "__init__.py").write_text("raise ImportError('openpyxl 已被測試遮蔽')\n", encoding="utf-8")
        env["PYTHONPATH"] = str(fake.parent)

    locked = None
    if name == "locked_xlsx":
        # 舊檔被開啟（例如 Excel 正在用）：os.replace 失敗，舊檔必須原封不動
        out.mkdir()
        (out / XLSX).write_bytes(LOCKED_OLD)
        locked = open(out / XLSX, "rb")  # noqa: SIM115  測試期間刻意保持開啟
    try:
        result = run_script(script, [str(csv_path), "--out", str(out), *extra], cwd=work, extra_env=env)
    finally:
        if locked is not None:
            locked.close()

    files: dict[str, Any] = {}
    if out.is_dir():
        for p in sorted(out.iterdir()):
            if p.name == XLSX and p.read_bytes() == LOCKED_OLD:
                files[p.name] = "<old file kept>"
            elif p.name == XLSX:
                files[p.name] = _xlsx_snapshot(p)
            elif p.name == HTML:
                files[p.name] = GENERATED.sub("<GENERATED>", p.read_text(encoding="utf-8")).replace("><", ">\n<").splitlines()
            else:
                files[p.name] = "<unexpected file>"
    tmp = {str(tmp_path): "<TMP>", str(tmp_path).replace("\\", "\\\\"): "<TMP>"}
    golden(TOOL, "report_racks_" + name, {
        "exit_code": result.exit_code,
        "stdout": [OS_MESSAGE.sub(r"\1: <os message>", line) for line in normalize(result.stdout, tmp)],
        "stderr": normalize(result.stderr, tmp),
        "files": files,
    })
