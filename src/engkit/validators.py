"""資料驗證的共用分類：錯誤（exit 1）與警告（不影響 exit）。

行為來源：scada-rack-dynamo ``validate_racks.py``（``Issue``、``ERROR``／``WARNING``、``_finite``、
編號重複以 casefold 比對、``main`` 的計數與 exit code）。各檢查規則與訊息文字留在工具內，
engkit 只提供分類、數字解析與 exit code。其他工具的狀態詞彙（dwg ``MATCH_UNCERTAIN``、
``INSUFFICIENT_EVIDENCE``、MEP ``CLASH``／``FAIL`` 等）屬證據或結果分類，不併入（SEMANTIC_DIFFS V-4～V-6）。
"""
from __future__ import annotations

import math
from collections.abc import Iterable
from typing import NamedTuple

from engkit.config import EXIT_DATA_ERROR, EXIT_OK

ERROR = "錯誤"
WARNING = "警告"


class Issue(NamedTuple):
    """一筆驗證結果。

    Attributes:
        level: 等級字串（預設詞彙為 :data:`ERROR`／:data:`WARNING`，逐字保留）。
        code: 對象識別（機櫃編號、檔案群組或「第 N 列」）。
        column: 欄位名稱；與整列或整檔有關時為空字串。
        message: 顯示給使用者的訊息（由工具提供，engkit 不改寫）。
    """

    level: str
    code: str
    column: str
    message: str


def parse_finite(text: str) -> float | None:
    """把文字解析為有限浮點數；無法解析或為 inf／nan 時回傳 None。

    沿用 ``float()`` 的規則：接受前後空白、科學記號、底線分位（``1_000``）與全形數字（SEMANTIC_DIFFS V-3）。

    Args:
        text: 儲存格文字。

    Returns:
        有限數值，或 None。
    """
    try:
        number = float(text)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def count_levels(issues: Iterable[Issue], error_level: str = ERROR) -> tuple[int, int]:
    """回傳 ``(錯誤數, 警告數)``；等級不是 ``error_level`` 的一律算警告（同 scada ``main``）。

    Args:
        issues: 驗證結果。
        error_level: 代表錯誤的等級字串；其他工具的詞彙以參數傳入，不改寫。

    Returns:
        錯誤數與警告數。
    """
    items = list(issues)
    errors = sum(1 for issue in items if issue.level == error_level)
    return errors, len(items) - errors


def exit_code(issues: Iterable[Issue], error_level: str = ERROR) -> int:
    """有任何錯誤時回傳 1（``EXIT_DATA_ERROR``），否則 0；警告不影響 exit code。

    Args:
        issues: 驗證結果。
        error_level: 代表錯誤的等級字串。

    Returns:
        0 或 1。
    """
    errors, _ = count_levels(issues, error_level)
    return EXIT_DATA_ERROR if errors else EXIT_OK


def duplicate_key(value: str) -> str:
    """編號重複判斷用的鍵：去除前後空白後 casefold（同 scada ``build_families`` 與 ``validate``）。

    Args:
        value: 原始編號。

    Returns:
        比對鍵；空白編號回傳空字串（呼叫端不應把空鍵列入重複判斷）。
    """
    return value.strip().casefold()
