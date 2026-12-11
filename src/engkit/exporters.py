"""報表輸出：CSV 逐列寫出（無資料仍寫表頭）與單檔原子替換（失敗保留舊版）。

行為來源：dwg_batch_tool ``analyze_dxf.write_csv``、``find_scada._write``、``layerstd.write_csv``、
``engineering_data.Store._csv``（四者相同）；scada-rack-dynamo ``report_racks.replace_atomically``。
缺選用套件時的訊息由各工具自行決定（決策 D-11）。差異見 docs/SEMANTIC_DIFFS.md E-1～E-7。
"""
from __future__ import annotations

import csv
import os
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

StrPath = str | os.PathLike[str]


def write_csv(path: StrPath, rows: Iterable[Mapping[str, Any]], fields: Sequence[str],
              make_parents: bool = False) -> Path:
    """以 UTF-8 BOM（Excel 可直接開）寫出 CSV：先寫表頭，再逐列寫出。

    沒有資料時仍輸出表頭；列中多出的鍵忽略，缺少的鍵寫空值；換行為 ``\\r\\n``（csv 模組預設）。
    覆寫既有檔案（非原子；需要失敗保留舊版時改用 :func:`replace_atomically`）。

    Args:
        path: 輸出檔。
        rows: 列資料，可為產生器（逐列讀取，不整批載入）。
        fields: 欄位順序。
        make_parents: 為真時自動建立上層資料夾（layerstd、engineering_data 的行為）；
            預設不建立，與 analyze_dxf、find_scada 相同。

    Returns:
        輸出檔路徑。

    Raises:
        OSError: 上層資料夾不存在（且未要求建立）、無寫入權限或檔案被鎖定。
    """
    target = Path(path)
    if make_parents:
        target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, list(fields), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return target


def replace_atomically(path: StrPath, write: Callable[[str], object]) -> None:
    """呼叫 ``write(tmp)`` 寫到同資料夾的 ``.<檔名>.tmp``，成功後再換入 ``path``。

    任何失敗（writer 拋出例外、缺套件、舊檔被鎖定導致無法替換）都保留舊檔並刪除暫存檔，
    例外原樣往外拋，由呼叫端決定如何呈現與是否繼續下一個檔案。

    Args:
        path: 目的檔。
        write: 接收暫存檔路徑（字串）並寫入內容的函式。

    Raises:
        Exception: ``write`` 拋出的任何例外，或 ``os.replace`` 的 OSError。
    """
    target = os.fspath(path)
    tmp = os.path.join(os.path.dirname(target), "." + os.path.basename(target) + ".tmp")
    try:
        write(tmp)
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
