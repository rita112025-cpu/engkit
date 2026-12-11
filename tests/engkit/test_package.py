"""套件骨架冒煙測試：可匯入、版本一致、帶型別標記、暫存 fixture 在專案內。"""
from __future__ import annotations

import tomllib
from importlib import resources
from pathlib import Path

import engkit

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_TMP = REPO_ROOT / ".pytest_tmp"


def test_version_matches_pyproject() -> None:
    meta = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert engkit.__version__ == meta["project"]["version"]


def test_package_ships_py_typed() -> None:
    assert resources.files("engkit").joinpath("py.typed").is_file()


def test_engkit_has_no_runtime_dependencies() -> None:
    meta = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert meta["project"]["dependencies"] == []


def test_project_tmp_is_inside_repo(project_tmp: Path) -> None:
    assert project_tmp.is_relative_to(PROJECT_TMP.resolve())
    (project_tmp / "中文 空白.txt").write_text("ok", encoding="utf-8")
