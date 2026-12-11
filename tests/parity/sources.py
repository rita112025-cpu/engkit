"""原工具原始碼位置解析（parity 測試唯讀使用）。

解析順序：環境變數 ``ENGKIT_SRC_<TOOL>`` → ``tools/<tool>/`` → 同層原 repo（過渡期，見 docs/DECISIONS.md D-02）。
都找不到時回傳 None，由測試 skip 並註明原因，不猜測其他位置。
"""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

# tools/ 下的目錄名 → 過渡期同層原 repo 的相對位置（相對於 engkit 的上一層）
SIBLING_SOURCES: dict[str, str] = {
    "scada_rack_dynamo": "dynamo-main/SCADA機櫃",
    "dwg_batch_tool": "dwg_batch_tool",
    "mep_tray": "MEP_tray",
    "revit_crosscheck": "revit-crosscheck",
}


def tool_source(tool: str) -> Path | None:
    """回傳工具原始碼目錄，找不到時回傳 None。

    Args:
        tool: tools/ 下的目錄名（如 ``scada_rack_dynamo``）。
    """
    env = os.environ.get("ENGKIT_SRC_" + tool.upper())
    candidates = [Path(env)] if env else []
    candidates.append(REPO_ROOT / "tools" / tool)
    if tool in SIBLING_SOURCES:
        candidates.append(REPO_ROOT.parent / SIBLING_SOURCES[tool])
    for c in candidates:
        if c.is_dir():
            return c
    return None
