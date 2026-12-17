"""revit-crosscheck 命令列的 golden 基線（S8；D-05）。

revit-crosscheck 不切換到 engkit（D-17），此快照只鎖定原行為，供日後任何改動對照：
有差異 exit 1、設定錯誤 exit 2、CSV 與 HTML 的內容（HTML 產生時間換成 <GENERATED>）。
"""
from __future__ import annotations

import re
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from golden import normalize, run_script

TOOL = "revit_crosscheck"
GENERATED = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}")
DRIVER = "import sys\nfrom revit_crosscheck.cli import main\nsys.exit(main())\n"

CASES = [
    ("examples_csv", ["model_schedule.txt"], ["equipment_list.csv"], "mapping.json"),
    ("bad_config", ["model_schedule.txt"], ["equipment_list.csv"], None),
]


@pytest.mark.parametrize(("name", "model", "docs", "config"), CASES, ids=[c[0] for c in CASES])
def test_crosscheck_cli_matches_golden(name: str, model: list[str], docs: list[str], config: str | None,
                                       tmp_path: Path, source_dir: Callable[[str], Path],
                                       golden: Callable[[str, str, Any], None]) -> None:
    pytest.importorskip("openpyxl")
    src = source_dir(TOOL)
    work = tmp_path / "work 資料"
    shutil.copytree(src / "examples", work)
    if config is None:
        (work / "壞設定.json").write_text('{"model": {}, "docs": {"key": "設備編號"}}', encoding="utf-8")
        config = "壞設定.json"
    driver = tmp_path / "run_crosscheck.py"
    driver.write_text(DRIVER, encoding="utf-8")
    out = work / "報告"
    result = run_script(driver, ["--model", *model, "--docs", *docs, "--config", config, "--out", str(out)],
                        cwd=work, extra_env={"PYTHONPATH": str(src)})

    tmp = {str(work): "<W>", str(work).replace("\\", "\\\\"): "<W>"}
    files: dict[str, list[str]] = {}
    if out.exists():
        for p in sorted(out.iterdir()):
            text = p.read_bytes().decode("utf-8-sig")
            files[p.name] = normalize([GENERATED.sub("<GENERATED>", line) for line in text.splitlines()], tmp)
    golden(TOOL, "cli_" + name, {
        "exit_code": result.exit_code,
        "stdout": normalize(result.stdout, tmp),
        "stderr": normalize(result.stderr, tmp),
        "files": files,
    })
