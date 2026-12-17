"""原工具原始碼位置解析（parity 測試唯讀使用）。

解析規則：
- 有設環境變數 ``ENGKIT_SRC_<TOOL>`` 時**只**用它（用來從原 repo 產生 golden）；路徑不存在就拋錯，
  不默默改用 ``tools/``，否則會拿切換後的版本當基準。
- 沒設時用 ``tools/<tool>/``；不存在回傳 None，由測試 skip 並註明原因。
同層原 repo 的過渡期退回已移除（D-02 過渡期結束，見 docs/DECISIONS.md D-19）。
"""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def tool_source(tool: str) -> Path | None:
    """回傳工具原始碼目錄，找不到時回傳 None。

    Args:
        tool: tools/ 下的目錄名（如 ``scada_rack_dynamo``）。

    Raises:
        FileNotFoundError: 設了 ``ENGKIT_SRC_<TOOL>`` 但該路徑不是資料夾。
    """
    env_name = "ENGKIT_SRC_" + tool.upper()
    env = os.environ.get(env_name)
    if env:
        path = Path(env)
        if not path.is_dir():
            raise FileNotFoundError(f"{env_name} 指向的資料夾不存在：{env}")
        return path
    local = REPO_ROOT / "tools" / tool
    return local if local.is_dir() else None
