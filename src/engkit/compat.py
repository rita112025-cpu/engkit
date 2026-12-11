"""舊工具相容層（遷移期）：以原函式名轉發到 engkit 新實作。

原工具模組以 ``from engkit.compat import <舊名>`` 取代原本的定義，
既有呼叫點與測試（例如 ``convert_single.safe_tmpdir``）不必修改。
遷移完成、呼叫點改用新名稱後，對應的別名才可移除（記錄於 docs/MIGRATION_STATUS.md）。
"""
from __future__ import annotations

from engkit.exporters import write_csv
from engkit.paths import is_ansi_representable as _ansi_ok
from engkit.paths import is_script_safe as _script_safe
from engkit.paths import safe_tmpdir
from engkit.paths import short_path as _short_path
from engkit.validators import parse_finite as _finite

__all__ = [
    # dwg_batch_tool scripts/convert_single.py
    "_short_path",
    "_script_safe",
    "safe_tmpdir",
    # dwg_batch_tool scripts/convert_batch.py
    "_ansi_ok",
    # dwg_batch_tool scripts/analyze_dxf.py（find_scada 以 _write 名稱匯入）
    "write_csv",
    # scada-rack-dynamo validate_racks.py（report_racks 以 v._finite 使用）
    "_finite",
]
