"""parity 測試共用 fixture：golden 比對、原工具位置。"""
from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from golden import assert_matches_golden  # noqa: E402
from sources import tool_source  # noqa: E402

INPUTS_ROOT = Path(__file__).resolve().parent / "inputs"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--update-golden", action="store_true", default=False,
                     help="以本次輸出覆寫 tests/parity/golden 快照")


@pytest.fixture
def golden(request: pytest.FixtureRequest) -> Callable[[str, str, Any], None]:
    """回傳 ``check(tool, name, actual)``，依 --update-golden 決定比對或寫入。"""
    update = bool(request.config.getoption("--update-golden"))

    def check(tool: str, name: str, actual: Any) -> None:
        assert_matches_golden(tool, name, actual, update=update)

    return check


@pytest.fixture
def source_dir() -> Callable[[str], Path]:
    """回傳 ``get(tool)``：原工具目錄；找不到時 skip 該測試（標示待補）。"""

    def get(tool: str) -> Path:
        path = tool_source(tool)
        if path is None:
            pytest.skip(f"待補：找不到 {tool} 原始碼（設 ENGKIT_SRC_{tool.upper()} 或放入 tools/{tool}）")
        return path

    return get


@pytest.fixture
def inputs_dir() -> Path:
    """parity 固定輸入根目錄 ``tests/parity/inputs``。"""
    return INPUTS_ROOT
