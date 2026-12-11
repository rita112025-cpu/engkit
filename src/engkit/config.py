"""設定檔載入（JSON）與相對路徑解析。

行為來源：dwg_batch_tool ``common.load_config`` / ``resolve``。差異見 docs/SEMANTIC_DIFFS.md C-1～C-7。
本模組只讀取設定，不寫回任何設定檔（含機敏欄位）。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

CONFIG_NAME = "config.json"
EXAMPLE_NAME = "config.example.json"

EXIT_OK = 0
EXIT_DATA_ERROR = 1
EXIT_ENV_MISSING = 3
"""環境或設定缺失的 exit code（對應 dwg_batch_tool env_check）。"""

StrPath = str | os.PathLike[str]


class ConfigNotFoundError(FileNotFoundError):
    """``config.json`` 與範本都不存在。

    繼承 FileNotFoundError，既有 ``except FileNotFoundError`` 照常攔截。

    Attributes:
        exit_code: 固定為 :data:`EXIT_ENV_MISSING`（3）。
    """

    exit_code = EXIT_ENV_MISSING


def load_config(root: StrPath, path: StrPath | None = None, encoding: str = "utf-8") -> dict[str, Any]:
    """載入設定。

    指定 ``path`` 時直接讀該檔（相對路徑以目前工作目錄為準，與 dwg 原行為相同）；
    未指定時依序讀 ``root/config.json``、``root/config.example.json``（範本預設），不猜測其他位置。

    Args:
        root: 工具根目錄。
        path: 明確指定的設定檔。
        encoding: 檔案編碼；dwg 為 ``utf-8``，revit-crosscheck 需傳 ``utf-8-sig``。

    Returns:
        JSON 物件。

    Raises:
        ConfigNotFoundError: 未指定 ``path`` 且兩個檔都不存在（exit code 3）。
        FileNotFoundError: 指定的 ``path`` 不存在。
        json.JSONDecodeError: 內容不是合法 JSON（含 ``utf-8`` 讀到 BOM 的情況）。
    """
    if path:
        target = Path(path)
    else:
        base = Path(root)
        target = base / CONFIG_NAME
        if not target.exists():
            example = base / EXAMPLE_NAME
            if not example.exists():
                raise ConfigNotFoundError(
                    f"找不到設定檔：{target}（也找不到 {example}）。"
                    "請複製 config.example.json 為 config.json 後再修改路徑。")
            target = example
    with open(target, encoding=encoding) as fh:
        data: dict[str, Any] = json.load(fh)
    return data


def resolve_path(cfg: dict[str, Any], key: str, root: StrPath) -> Path:
    """取得設定中的路徑：絕對路徑原樣回傳，相對路徑接在 ``root`` 之後。

    空字串得到 ``root`` 本身（原行為保留，不視為錯誤）。

    Raises:
        KeyError: 設定沒有 ``key``。
    """
    p = Path(cfg[key])
    return p if p.is_absolute() else Path(root) / p
