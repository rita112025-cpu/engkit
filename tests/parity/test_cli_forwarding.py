"""統一 CLI 與工具原入口逐行等價（S7）。

同一份輸入分別以「直接執行工具腳本」與「``python -m engkit <子命令>``」執行，
stdout、stderr 與 exit code 必須完全相同（暫存路徑正規化後）。工具腳本本身的輸出已由其他 golden 鎖定。
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import engkit
from golden import RunResult, normalize, run_script
from scada_inputs import prepare

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "tools"
ENGKIT_MAIN = Path(engkit.__file__).resolve().parent / "__main__.py"
SCADA = TOOLS / "scada_rack_dynamo"
SCADA_INPUTS = REPO / "tests" / "parity" / "inputs" / "scada_rack_dynamo"

VALIDATE_INPUTS = ["SCADA_Racks_SoW_V6.csv", "synthetic_errors.csv", "empty_rows.csv",
                   "missing_column.csv", "room_cache.csv", "numbers.csv", None]
REPORT_CASES = [("SCADA_Racks_SoW_V6.csv", []), ("synthetic_errors.csv", []),
                ("synthetic_errors.csv", ["--force"]), ("empty_rows.csv", []), ("room_cache.csv", [])]


def _workdir(base: Path, input_name: str | None) -> Path:
    base.mkdir()
    if input_name is None:
        return base / "不存在.csv"
    shutil.copyfile(SCADA_INPUTS / input_name, base / input_name)
    prepare(input_name, base)
    return base / input_name


def _view(result: RunResult, work: Path) -> dict[str, object]:
    tmp = {str(work): "<W>", str(work).replace("\\", "\\\\"): "<W>"}
    return {"exit_code": result.exit_code, "stdout": normalize(result.stdout, tmp),
            "stderr": normalize(result.stderr, tmp)}


@pytest.mark.parametrize("input_name", VALIDATE_INPUTS, ids=lambda n: n or "unreadable")
def test_validate_matches_direct_script(input_name: str | None, tmp_path: Path) -> None:
    direct_csv = _workdir(tmp_path / "direct", input_name)
    cli_csv = _workdir(tmp_path / "cli", input_name)
    direct = run_script(SCADA / "validate_racks.py", [str(direct_csv)], cwd=direct_csv.parent)
    via_cli = run_script(ENGKIT_MAIN, ["validate", "scada-racks", str(cli_csv)], cwd=cli_csv.parent)
    assert _view(via_cli, cli_csv.parent) == _view(direct, direct_csv.parent)


@pytest.mark.parametrize(("input_name", "extra"), REPORT_CASES,
                         ids=[c[0] + "".join(c[1]) for c in REPORT_CASES])
def test_report_matches_direct_script(input_name: str, extra: list[str], tmp_path: Path) -> None:
    views, outputs = [], []
    for label, argv_prefix, script in (("direct", [], SCADA / "report_racks.py"),
                                       ("cli", ["report", "scada-racks"], ENGKIT_MAIN)):
        csv_path = _workdir(tmp_path / label, input_name)
        out = csv_path.parent / "報表 輸出"
        result = run_script(script, [*argv_prefix, str(csv_path), "--out", str(out), *extra], cwd=csv_path.parent)
        views.append(_view(result, csv_path.parent))
        outputs.append(sorted(p.name for p in out.iterdir()) if out.exists() else None)
    assert views[1] == views[0]
    assert outputs[1] == outputs[0]


def test_env_check_matches_direct_script(tmp_path: Path) -> None:
    """dwg env_check 會寫 environment_check.txt 與 errors.log，故在暫存的工具副本中執行。"""
    tool = tmp_path / "tools" / "dwg_batch_tool"
    shutil.copytree(TOOLS / "dwg_batch_tool" / "scripts", tool / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__"))
    # 範本的 output_dir 指向 D:/drawings/output；改用暫存設定，env_check 失敗時的 errors.log 才會留在暫存區
    config = json.loads((TOOLS / "dwg_batch_tool" / "config.example.json").read_text(encoding="utf-8"))
    config.update(input_dir=str(tmp_path / "in"), output_dir=str(tmp_path / "out"))
    (tool / "config.json").write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
    direct = run_script(tool / "scripts" / "env_check.py", [], cwd=tmp_path)
    report_direct = (tool / "environment_check.txt").read_text(encoding="utf-8")
    (tool / "environment_check.txt").unlink()
    via_cli = run_script(ENGKIT_MAIN, ["env-check", "dwg-batch-tool"], cwd=tmp_path,
                         extra_env={"ENGKIT_TOOLS_DIR": str(tmp_path / "tools")})
    assert via_cli.exit_code == direct.exit_code
    assert via_cli.exit_code in (0, 3)
    assert via_cli.stdout == direct.stdout
    assert (tool / "environment_check.txt").read_text(encoding="utf-8") == report_direct
    if direct.exit_code == 3:
        log = (tmp_path / "out" / "logs" / "errors.log").read_text(encoding="utf-8").splitlines()
        assert [line.split("] ", 1)[1] for line in log] == ["env_check FAIL", "env_check FAIL"]
