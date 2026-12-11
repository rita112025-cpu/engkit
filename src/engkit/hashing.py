"""SHA-256 計算、轉檔前後完整性比對與 UTC 時間戳。

來源唯讀承諾：本模組對來源檔只以 ``rb`` 開啟，任何函式都不寫入來源。
行為來源：dwg_batch_tool ``convert_single.sha256`` / ``copy_hashed``、``pipeline`` 的 file_id 與 parsed_at；
MEP_tray ``versioning.file_sha256`` 結果相同。差異見 docs/SEMANTIC_DIFFS.md H-1～H-6。
"""
from __future__ import annotations

import datetime
import hashlib
import os
from pathlib import Path

CHUNK_SIZE = 1 << 20
"""預設讀取分塊大小（1 MiB），與 dwg_batch_tool／MEP_tray 相同。"""

StrPath = str | os.PathLike[str]


def sha256_file(path: StrPath, chunk_size: int = CHUNK_SIZE) -> str:
    """回傳檔案內容的 SHA-256（小寫十六進位）。

    Args:
        path: 檔案路徑（唯讀開啟）。
        chunk_size: 每次讀取的位元組數。

    Returns:
        64 字元十六進位字串。

    Raises:
        OSError: 檔案不存在、被鎖定或無讀取權限。
    """
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def is_unchanged(path: StrPath, before: str) -> bool:
    """處理後重算雜湊並與處理前的值比對（「轉檔前後比對」的後半段）。

    何時取得 ``before``、不一致時如何標記，由呼叫端決定（SEMANTIC_DIFFS H-3）。

    Args:
        path: 要確認的檔案。
        before: 處理前以 :func:`sha256_file` 取得的雜湊。

    Returns:
        內容未變動為 True。

    Raises:
        OSError: 檔案已不存在或無法讀取。
    """
    return sha256_file(path) == before


def copy_hashed(src: StrPath, dest: StrPath, chunk_size: int = CHUNK_SIZE) -> str:
    """複製 ``src`` 到 ``dest``，並回傳讀取內容的 SHA-256。

    同一次讀取同時寫副本與計算雜湊，來源只掃描一次。自動建立 ``dest`` 的父資料夾；
    複製失敗時刪除不完整的副本後再拋出例外。

    Args:
        src: 來源檔（唯讀開啟）。
        dest: 目的檔（覆寫）。
        chunk_size: 每次讀取的位元組數。

    Returns:
        來源內容的 SHA-256。

    Raises:
        OSError: 讀取來源或寫入目的失敗。
    """
    target = Path(dest)
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    try:
        with open(src, "rb") as src_fh, open(target, "wb") as dest_fh:
            while chunk := src_fh.read(chunk_size):
                digest.update(chunk)
                dest_fh.write(chunk)
    except OSError:
        target.unlink(missing_ok=True)
        raise
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    """回傳字串（UTF-8 編碼）的 SHA-256 全長；需要截斷時由呼叫端切片。"""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def utc_timestamp(now: datetime.datetime | None = None) -> str:
    """回傳 ISO 8601 UTC 時間（含微秒與 ``+00:00``），供檔案索引紀錄。

    Args:
        now: 指定時間；需帶時區（會換算為 UTC）。省略時取目前時間。
    """
    moment = now if now is not None else datetime.datetime.now(datetime.timezone.utc)
    return moment.astimezone(datetime.timezone.utc).isoformat()
