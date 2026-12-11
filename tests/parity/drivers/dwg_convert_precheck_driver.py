"""以子行程跑 dwg_batch_tool ``convert_batch.convert_many`` 的「轉檔前檢查」，不需 AutoCAD（parity 用）。

涵蓋 S3 切換的兩個分支：輸出資料夾無寫入權限（``require_writable``）、
路徑無法以 ANSI 表示時改用唯讀副本（``_ansi_ok``）。
``_run_launch`` 以替身取代：對每個工作回報「開啟了正確的圖面」但不產生 DXF，
後續流程（finalize、errors.log、副本清除）照原程式執行。

用法：python dwg_convert_precheck_driver.py <scripts 資料夾> <工作資料夾>
stdout 最後一行為 JSON。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any


def main(argv: list[str]) -> int:
    scripts, work_arg = argv[1:3]
    sys.path.insert(0, scripts)
    import convert_batch  # type: ignore[import-not-found]

    work = Path(work_arg)
    inp, out = work / "in", work / "out"
    inp.mkdir(parents=True)
    items = [
        (inp / "a.dwg", out / "a.dxf"),
        (inp / "🙂 圖.dwg", out / "smile.dxf"),     # emoji 不在任何 ANSI 字碼頁 → 改用副本
        (inp / "c.dwg", out / "locked" / "c.dxf"),  # 輸出資料夾模擬為不可寫
    ]
    for dwg, _ in items:
        dwg.write_bytes(b"AC1032 synthetic")
    locked = out / "locked"
    real_access = os.access

    def fake_access(path: Any, mode: int, *args: Any, **kwargs: Any) -> bool:
        if mode == os.W_OK and Path(path) == locked:
            return False
        return real_access(path, mode, *args, **kwargs)

    os.access = fake_access

    launched: list[dict[str, Any]] = []

    def fake_run_launch(jobs: list[dict[str, Any]], accore: Any, cfg: Any, timeout: Any, stop_event: Any,
                        on_start: Any, finalize: Any, tmpdir: Path, logs: Path,
                        base: Any) -> tuple[int, bool, str, int]:
        for job in jobs:
            spath = job["spath"]
            copy = Path(spath).name.startswith("in_")
            launched.append({"source": Path(job["dwg"]).name, "uses_copy": copy,
                             "copy_exists_during_run": copy and Path(spath).is_file()})
            finalize(job, Path(spath).name, 0.0)
        return len(jobs), False, "", 0

    convert_batch._run_launch = fake_run_launch
    cfg = {"output_dir": str(out)}
    results = convert_batch.convert_many(items, "fake-accoreconsole.exe", cfg, timeout=5)

    def clean(text: str) -> str:
        for form in (str(work), str(work).replace("\\", "/")):
            text = text.replace(form, "<WORK>")
        return re.sub(r"in_[0-9a-f]{8}\.dwg", "in_<UUID>.dwg", text)

    errors_log = (out / "logs" / "errors.log").read_text(encoding="utf-8").splitlines()
    tmp_copies = sorted(clean(p.name) for p in work.rglob("in_*.dwg"))
    print(json.dumps({
        "results": [{k: clean(str(r.get(k))) for k in ("source", "output", "status", "error")} for r in results],
        "launched": launched,
        "errors_log": [clean(re.sub(r"^\[[^\]]+\] ", "", line)) for line in errors_log],
        "copies_left": tmp_copies,
        "sources_unchanged": all(d.read_bytes() == b"AC1032 synthetic" for d, _ in items),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
