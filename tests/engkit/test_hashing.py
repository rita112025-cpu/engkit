"""engkit.hashing：行為對照 dwg_batch_tool convert_single.sha256／copy_hashed（SEMANTIC_DIFFS H-1～H-6）。"""
from __future__ import annotations

import builtins
import datetime
import hashlib
import os
from pathlib import Path
from typing import Any

import pytest

from engkit import hashing

EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def test_sha256_file_known_values(project_tmp: Path) -> None:
    empty = project_tmp / "空.bin"
    empty.write_bytes(b"")
    abc = project_tmp / "中文 檔名.dwg"
    abc.write_bytes(b"abc")
    assert hashing.sha256_file(empty) == EMPTY_SHA256
    assert hashing.sha256_file(abc) == hashlib.sha256(b"abc").hexdigest()


def test_sha256_file_is_stable_across_chunk_sizes(project_tmp: Path) -> None:
    data = os.urandom(3 * 1024 + 17)
    p = project_tmp / "a.bin"
    p.write_bytes(data)
    expected = hashlib.sha256(data).hexdigest()
    assert hashing.sha256_file(p) == expected
    assert hashing.sha256_file(p, chunk_size=7) == expected
    assert hashing.CHUNK_SIZE == 1 << 20


def test_source_is_never_opened_for_writing(project_tmp: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """來源唯讀承諾：sha256_file／is_unchanged／copy_hashed 對來源只用 rb。"""
    src = project_tmp / "src.dwg"
    src.write_bytes(b"AC1032 data")
    before_stat = src.stat()
    modes: list[tuple[str, str]] = []
    real_open = builtins.open

    def spy(file: Any, mode: str = "r", *args: Any, **kwargs: Any) -> Any:
        modes.append((str(file), mode))
        return real_open(file, mode, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", spy)
    digest = hashing.sha256_file(src)
    assert hashing.is_unchanged(src, digest)
    hashing.copy_hashed(src, project_tmp / "out" / "copy.dwg")
    monkeypatch.undo()

    assert [m for f, m in modes if f == str(src)] == ["rb", "rb", "rb"]
    assert src.stat().st_mtime_ns == before_stat.st_mtime_ns
    assert src.read_bytes() == b"AC1032 data"


def test_before_after_comparison_flow(project_tmp: Path) -> None:
    """轉檔前記 before、轉檔後重算：未變動為 True，被改寫為 False。"""
    src = project_tmp / "a.dwg"
    src.write_bytes(b"v1")
    before = hashing.sha256_file(src)
    assert hashing.is_unchanged(src, before) is True
    src.write_bytes(b"v2")
    assert hashing.is_unchanged(src, before) is False


def test_is_unchanged_with_missing_file_raises(project_tmp: Path) -> None:
    with pytest.raises(FileNotFoundError):
        hashing.is_unchanged(project_tmp / "不存在.dwg", EMPTY_SHA256)


def test_copy_hashed_copies_and_returns_digest(project_tmp: Path) -> None:
    src = project_tmp / "src.bin"
    src.write_bytes(b"x" * 5000)
    dest = project_tmp / "新 資料夾" / "copy.bin"
    digest = hashing.copy_hashed(src, dest, chunk_size=1000)
    assert dest.read_bytes() == src.read_bytes()
    assert digest == hashlib.sha256(b"x" * 5000).hexdigest()


def test_copy_hashed_removes_partial_copy_on_error(project_tmp: Path) -> None:
    dest = project_tmp / "out" / "copy.bin"
    with pytest.raises(OSError):
        hashing.copy_hashed(project_tmp / "missing.bin", dest)
    assert not dest.exists()


def test_sha256_text_matches_dwg_file_id() -> None:
    path = r"D:\圖說\SB12 平面.dwg"
    assert hashing.sha256_text(path) == hashlib.sha256(path.encode()).hexdigest()
    assert len(hashing.sha256_text(path)) == 64


def test_utc_timestamp_format() -> None:
    fixed = datetime.datetime(2026, 12, 11, 1, 2, 3, 456789, tzinfo=datetime.timezone.utc)
    assert hashing.utc_timestamp(fixed) == "2026-12-11T01:02:03.456789+00:00"
    now = datetime.datetime.fromisoformat(hashing.utc_timestamp())
    assert now.utcoffset() == datetime.timedelta(0)


def test_utc_timestamp_converts_aware_local_time() -> None:
    taipei = datetime.timezone(datetime.timedelta(hours=8))
    local = datetime.datetime(2026, 12, 11, 9, 0, tzinfo=taipei)
    assert hashing.utc_timestamp(local) == "2026-12-11T01:00:00+00:00"
