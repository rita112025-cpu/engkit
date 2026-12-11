"""套件骨架冒煙測試：可匯入、版本一致、帶型別標記、暫存 fixture 在專案內。"""
from __future__ import annotations

import re
from importlib import resources
from pathlib import Path

import engkit

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_TMP = REPO_ROOT / ".pytest_tmp"


def _project_field(name: str) -> str:
    """讀 pyproject [project] 區段的單行欄位（不用 tomllib：它在 3.11 才有，engkit 支援 3.10）。"""
    text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    section = text.split("[project]", 1)[1].split("\n[", 1)[0]
    match = re.search(rf"^{name}\s*=\s*(.+)$", section, re.M)
    assert match, name
    return match.group(1).strip()


def test_version_matches_pyproject() -> None:
    assert engkit.__version__ == _project_field("version").strip('"')


def test_package_ships_py_typed() -> None:
    assert resources.files("engkit").joinpath("py.typed").is_file()


def test_engkit_has_no_runtime_dependencies() -> None:
    assert _project_field("dependencies") == "[]"


def test_project_tmp_is_inside_repo(project_tmp: Path) -> None:
    assert project_tmp.is_relative_to(PROJECT_TMP.resolve())
    (project_tmp / "中文 空白.txt").write_text("ok", encoding="utf-8")
