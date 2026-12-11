"""engkit 單元測試共用 fixture。"""
from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_TMP = REPO_ROOT / ".pytest_tmp"


@pytest.fixture
def project_tmp(tmp_path: Path) -> Path:
    """專案內暫存資料夾（``.pytest_tmp`` 底下），不用 %TEMP%。

    依賴 pyproject 的 ``--basetemp=.pytest_tmp``；若被命令列覆寫到專案外則直接失敗，
    避免測試在權限受限的 %TEMP% 靜默執行。
    """
    resolved = tmp_path.resolve()
    if not resolved.is_relative_to(PROJECT_TMP.resolve()):
        pytest.fail(f"暫存資料夾不在專案內 .pytest_tmp：{resolved}")
    return resolved
