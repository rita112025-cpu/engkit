"""dwg_batch_tool ``convert_batch.convert_many`` 轉檔前檢查的 golden（review A-3）。

這兩個分支原本只在需要 AutoCAD 的測試中執行，無 AutoCAD 環境全被 skip；
此處以替身取代 accoreconsole 啟動，驗證「不可寫輸出資料夾」與「非 ANSI 路徑改用副本」切換前後一致。
"""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from golden import run_script

pytest.importorskip("ezdxf")

TOOL = "dwg_batch_tool"
DRIVER = Path(__file__).resolve().parent / "drivers" / "dwg_convert_precheck_driver.py"


def test_convert_precheck_matches_golden(tmp_path: Path, source_dir: Callable[[str], Path],
                                         golden: Callable[[str, str, Any], None]) -> None:
    scripts = source_dir(TOOL) / "scripts"
    result = run_script(DRIVER, [str(scripts), str(tmp_path / "work")], cwd=tmp_path)
    assert result.exit_code == 0, "\n".join(result.stderr)
    payload = json.loads(result.stdout[-1])
    assert payload["sources_unchanged"] is True
    golden(TOOL, "convert_precheck", payload)
