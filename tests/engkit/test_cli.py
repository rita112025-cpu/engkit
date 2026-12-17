"""engkit.cli：子命令分派、exit code（0/1/2/3）與錯誤訊息（DECISIONS D-16）。

轉發到工具腳本的部分以假工具資料夾測試；與真實工具輸出逐行相同的對照在 tests/parity/test_cli_forwarding.py。
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

from engkit import cli
from engkit.config import EXIT_DATA_ERROR, EXIT_ENV_MISSING, EXIT_OK

STUB = """import sys
sys.stdout.reconfigure(encoding="utf-8")
print("argv=" + "|".join(sys.argv[1:]))
sys.exit(int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 7)
"""


@pytest.fixture
def fake_tools(project_tmp: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = project_tmp / "tools"
    (root / "scada_rack_dynamo").mkdir(parents=True)
    (root / "dwg_batch_tool" / "scripts").mkdir(parents=True)
    for rel in ("scada_rack_dynamo/validate_racks.py", "scada_rack_dynamo/report_racks.py",
                "dwg_batch_tool/scripts/env_check.py"):
        (root / rel).write_text(STUB, encoding="utf-8")
    monkeypatch.setenv(cli.TOOLS_ENV, str(root))
    return root


# ---------- hash ----------

def test_hash_prints_digest_and_path(project_tmp: Path, capsys: pytest.CaptureFixture[str]) -> None:
    a = project_tmp / "圖 A.dwg"
    a.write_bytes(b"abc")
    assert cli.main(["hash", str(a)]) == EXIT_OK
    assert capsys.readouterr().out == f"{hashlib.sha256(b'abc').hexdigest()}  {a}\n"


def test_hash_missing_file_continues_and_exits_1(project_tmp: Path, capsys: pytest.CaptureFixture[str]) -> None:
    a, missing = project_tmp / "a.txt", project_tmp / "不存在.txt"
    a.write_bytes(b"")
    assert cli.main(["hash", str(missing), str(a)]) == EXIT_DATA_ERROR
    out, err = capsys.readouterr()
    assert out == f"{hashlib.sha256(b'').hexdigest()}  {a}\n"
    assert err.startswith(f"[錯誤] 無法讀取 {missing}: FileNotFoundError")


def test_hash_never_opens_source_for_writing(project_tmp: Path) -> None:
    a = project_tmp / "ro.dwg"
    a.write_bytes(b"x")
    a.chmod(0o444)
    try:
        assert cli.main(["hash", str(a)]) == EXIT_OK
    finally:
        a.chmod(0o666)


# ---------- usage errors ----------

def test_unknown_tool_exits_2_with_message(fake_tools: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["validate", "revit-x", "a.csv"]) == cli.EXIT_USAGE
    assert capsys.readouterr().err.strip() == "未知的工具：revit-x（可用：dwg-batch-tool、scada-racks）"


def test_unsupported_subcommand_exits_2(fake_tools: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["env-check", "scada-racks"]) == cli.EXIT_USAGE
    assert capsys.readouterr().err.strip() == "scada-racks 不支援 env-check（支援：report、validate）"


def test_no_subcommand_exits_2(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main([]) == cli.EXIT_USAGE


# ---------- environment ----------

def test_missing_tools_dir_exits_3(project_tmp: Path, monkeypatch: pytest.MonkeyPatch,
                                   capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv(cli.TOOLS_ENV, str(project_tmp / "nowhere"))
    assert cli.main(["validate", "scada-racks", "a.csv"]) == EXIT_ENV_MISSING
    assert "找不到工具腳本" in capsys.readouterr().err


def test_default_tools_dir_is_repo_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(cli.TOOLS_ENV, raising=False)
    assert cli.tools_dir() == Path(__file__).resolve().parents[2] / "tools"


# ---------- forwarding ----------

def test_validate_forwards_args_and_exit_code(fake_tools: Path, capfd: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["validate", "scada-racks", "3"]) == 3
    assert capfd.readouterr().out.strip() == "argv=3"


def test_report_forwards_out_and_force(fake_tools: Path, capfd: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["report", "scada-racks", "in 1.csv", "--out", "報表 輸出", "--force"]) == 7
    assert capfd.readouterr().out.strip() == "argv=in 1.csv|--out|報表 輸出|--force"


def test_report_without_options_passes_only_input(fake_tools: Path, capfd: pytest.CaptureFixture[str]) -> None:
    cli.main(["report", "scada-racks", "x.csv"])
    assert capfd.readouterr().out.strip() == "argv=x.csv"


def test_env_check_forwards_exit_3(fake_tools: Path, capfd: pytest.CaptureFixture[str]) -> None:
    (fake_tools / "dwg_batch_tool" / "scripts" / "env_check.py").write_text(
        "import sys\nprint('test status: FAIL')\nsys.exit(3)\n", encoding="utf-8")
    assert cli.main(["env-check", "dwg-batch-tool"]) == EXIT_ENV_MISSING
    assert capfd.readouterr().out.strip() == "test status: FAIL"


def test_forwarding_uses_current_interpreter(fake_tools: Path, capfd: pytest.CaptureFixture[str]) -> None:
    (fake_tools / "scada_rack_dynamo" / "validate_racks.py").write_text(
        "import sys\nprint(sys.executable)\n", encoding="utf-8")
    assert cli.main(["validate", "scada-racks", "a.csv"]) == EXIT_OK
    assert Path(capfd.readouterr().out.strip()) == Path(sys.executable)
