"""dwg_batch_tool 報表輸出的 golden（S4）：analyze_dxf／find_scada 的 CSV、JSON 與 layerstd 的 CSV＋HTML。

``no_dxf`` 案例確認「無資料仍輸出表頭」。HTML 的產生時間換成 <GENERATED>，暫存路徑換成 <TMP>。
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from golden import run_script

pytest.importorskip("ezdxf")

TOOL = "dwg_batch_tool"
DRIVER = Path(__file__).resolve().parent / "drivers" / "dwg_exports_driver.py"
GENERATED = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}(?!:)")


@pytest.mark.parametrize("case", ["with_dxf", "no_dxf"])
def test_dwg_exports_match_golden(case: str, tmp_path: Path, inputs_dir: Path,
                                  source_dir: Callable[[str], Path],
                                  golden: Callable[[str, str, Any], None]) -> None:
    dxf = str(inputs_dir / TOOL / "mixed" / "drawing.dxf") if case == "with_dxf" else "-"
    work = tmp_path / "work"
    result = run_script(DRIVER, [str(source_dir(TOOL)), dxf, str(work)], cwd=tmp_path)
    assert result.exit_code == 0, "\n".join(result.stderr)

    def clean(text: str) -> str:
        for width in (4, 2, 1):
            text = text.replace(str(tmp_path).replace("\\", "\\" * width), "<TMP>")
        return GENERATED.sub("<GENERATED>", text)

    out = work / "out"
    files: dict[str, Any] = {}
    for p in sorted(out.rglob("*")):
        rel = p.relative_to(out).as_posix()
        if not p.is_file() or rel.startswith("dxf/"):
            continue
        raw = p.read_bytes()
        files[rel] = {
            "bom": raw.startswith(b"\xef\xbb\xbf"),
            "crlf": b"\r\n" in raw,
            "lines": clean(raw.decode("utf-8-sig")).splitlines(),
        }
    golden(TOOL, "exports_" + case, {
        "result": json.loads(clean(result.stdout[-1])),
        "files": files,
    })
