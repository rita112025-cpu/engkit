"""scada-rack-dynamo parity 輸入的執行期準備。

房間快取的鍵是建築模型的**絕對路徑**，只能在暫存資料夾建立後產生，所以不放成靜態檔。
格式照 scada_racks.RoomCache：{模型路徑: {"position": [...], "rooms": [{name, number, x, y, z}], "mtime": ...}}。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOM_CACHE_INPUT = "room_cache.csv"
CACHED_MODEL = "模型\\SB12 建築.rvt"
UNCACHED_MODEL = "模型\\未快取.rvt"


def prepare(input_name: str, work: Path) -> None:
    """依輸入檔需要，在 ``work``（CSV 所在資料夾）建立模型佔位檔與房間快取。"""
    if input_name != ROOM_CACHE_INPUT:
        return
    for model in (CACHED_MODEL, UNCACHED_MODEL):
        path = Path(os.path.normpath(os.path.join(work, model)))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")  # 只需存在；validate／report 不讀模型內容
    cached = os.path.normpath(os.path.join(work, CACHED_MODEL))
    cache = {cached: {"position": [0, 0, 0, 0], "mtime": 0, "rooms": [
        {"name": "SCADA 設備室", "number": "B1-12", "x": 1.0, "y": 2.0, "z": 0.0},
        {"name": "通訊機房", "number": "B1-07", "x": 3.0, "y": 4.0, "z": 0.0},
        {"name": "壞資料", "number": 7, "x": 0.0, "y": 0.0, "z": 0.0},  # number 不是字串 → 載入時丟棄
    ]}}
    (work / "建築模型房間快取.json").write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
