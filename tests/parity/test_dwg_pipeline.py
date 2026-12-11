"""dwg_batch_tool ``pipeline.run_multiformat`` 對合成資料夾的 golden 快照（S3）。

涵蓋 paths 相關行為：輸出在輸入外、輸出在輸入內（自動排除輸出樹）、輸出等於輸入與輸入在輸出內（拒絕）。
比對 summary、輸出檔清單與所有 CSV／JSON 報表內容；project.db 不比二進位（其內容已匯出成 database/*.csv）。
環境相關值：暫存路徑 → <TMP>、ISO 時間 → <TS>、路徑字串雜湊（file_id 與檔名 token）→ <PATH_HASH:相對路徑>。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from golden import run_script

pytest.importorskip("ezdxf")

TOOL = "dwg_batch_tool"
DRIVER = Path(__file__).resolve().parent / "drivers" / "dwg_pipeline_driver.py"
ISO_TS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(\+00:00|Z)?")


def _layout(case: str, root: Path, src: Path) -> tuple[Path, Path]:
    """依案例在 root 下擺放輸入與輸出，回傳 (input, output)。"""
    if case == "out_outside":
        inp, out = root / "in", root / "out"
    elif case == "out_inside_input":
        inp = root / "in"
        out = inp / "output"
    elif case == "out_equals_input":
        inp = out = root / "in"
    elif case == "input_inside_output":
        out = root / "out"
        inp = out / "in"
    else:
        raise AssertionError(case)
    shutil.copytree(src, inp)
    if case == "out_inside_input":
        # 輸出樹內殘留上次結果：必須被排除，不得被當成輸入解析
        stale = out / "excel"
        stale.mkdir(parents=True)
        (stale / "stale_boq.csv").write_text("Item No.,Qty\r\n999,1\r\n", encoding="utf-8")
    return inp, out


def _replacements(tmp: Path, inp: Path) -> dict[str, str]:
    rep: dict[str, str] = {}
    for p in sorted(inp.rglob("*")):
        if p.is_file():
            full = hashlib.sha256(str(p.resolve()).encode()).hexdigest()
            label = f"<PATH_HASH:{p.relative_to(inp).as_posix()}>"
            rep[full] = label
            rep[full[:16]] = label
            rep[full[:12]] = label
    # 路徑可能經多層 JSON 跳脫（properties_json 內再包 JSON），反斜線為 1、2、4 倍
    for width in (1, 2, 4):
        rep[str(tmp).replace("\\", "\\" * width)] = "<TMP>"
    rep[str(tmp).replace("\\", "/")] = "<TMP>"
    return rep


def _clean(text: str, rep: dict[str, str]) -> str:
    for k in sorted(rep, key=len, reverse=True):
        text = text.replace(k, rep[k])
    return ISO_TS.sub("<TS>", text)


@pytest.mark.parametrize("case", ["out_outside", "out_inside_input", "out_equals_input", "input_inside_output"])
def test_pipeline_matches_golden(case: str, tmp_path: Path, inputs_dir: Path,
                                 source_dir: Callable[[str], Path],
                                 golden: Callable[[str, str, Any], None]) -> None:
    scripts = source_dir(TOOL) / "scripts"
    inp, out = _layout(case, tmp_path, inputs_dir / TOOL / "mixed")
    before = {p: p.read_bytes() for p in inp.rglob("*") if p.is_file()}

    result = run_script(DRIVER, [str(scripts), str(inp), str(out)], cwd=tmp_path)

    rep = _replacements(tmp_path, inp)
    payload = json.loads(result.stdout[-1]) if result.stdout else {}
    summary = payload.get("summary")
    if isinstance(summary, dict):
        summary.pop("elapsed", None)
    files: dict[str, Any] = {}
    if out.is_dir() and "error" not in payload:
        for p in sorted(out.rglob("*")):
            if not p.is_file():
                continue
            rel = _clean(p.relative_to(out).as_posix(), rep)
            if p.suffix in (".csv", ".json"):
                files[rel] = _clean(p.read_text(encoding="utf-8-sig"), rep).splitlines()
            else:
                files[rel] = "<binary>"
    # 來源唯讀：輸入檔（不含輸出樹）逐位元組不變
    for p, data in before.items():
        assert p.read_bytes() == data, f"來源被修改：{p}"

    golden(TOOL, "pipeline_" + case, {
        "exit_code": result.exit_code,
        "payload": json.loads(_clean(json.dumps(payload, ensure_ascii=False), rep)),
        "stderr": [_clean(line, rep) for line in result.stderr],
        "files": files,
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
    })
