"""scada-rack-dynamo ``validate_racks.py`` 的 golden 快照（S0 第一組）。

原腳本唯讀執行；輸入先複製到暫存資料夾，讓建築模型相對路徑與房間快取都不受環境影響
（快取不存在、模型路徑不存在 → 輸出固定）。
"""
from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from golden import normalize, run_script
from scada_inputs import prepare

TOOL = "scada_rack_dynamo"

CASES = [
    # (快照名, 輸入檔；None 表示刻意不存在的檔案)
    ("sow_v6", "SCADA_Racks_SoW_V6.csv"),
    ("synthetic_errors", "synthetic_errors.csv"),
    ("empty_rows", "empty_rows.csv"),
    ("missing_column", "missing_column.csv"),
    ("unreadable_file", None),
    ("room_cache", "room_cache.csv"),
    ("numbers", "numbers.csv"),
]


@pytest.mark.parametrize(("name", "input_name"), CASES, ids=[c[0] for c in CASES])
def test_validate_racks_matches_golden(name: str, input_name: str | None, tmp_path: Path,
                                       inputs_dir: Path, source_dir: Callable[[str], Path],
                                       golden: Callable[[str, str, Any], None]) -> None:
    script = source_dir(TOOL) / "validate_racks.py"
    if input_name is None:
        csv_path = tmp_path / "不存在.csv"
    else:
        csv_path = tmp_path / input_name
        shutil.copyfile(inputs_dir / TOOL / input_name, csv_path)
        prepare(input_name, tmp_path)

    result = run_script(script, [str(csv_path)], cwd=tmp_path)

    # 例外訊息以 repr 顯示路徑（反斜線加倍），兩種寫法都要替換
    tmp = {str(tmp_path): "<TMP>", str(tmp_path).replace("\\", "\\\\"): "<TMP>"}
    golden(TOOL, "validate_racks_" + name, {
        "exit_code": result.exit_code,
        "stdout": normalize(result.stdout, tmp),
        "stderr": normalize(result.stderr, tmp),
    })
