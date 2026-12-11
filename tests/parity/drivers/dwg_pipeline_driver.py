"""以子行程呼叫 dwg_batch_tool ``pipeline.run_multiformat``，輸出 JSON 結果（parity 用）。

用法：python dwg_pipeline_driver.py <scripts 資料夾> <input> <output>
stdout 最後一行為 JSON：{"summary": {...}} 或 {"error": "例外型別: 訊息"}。
不修改原工具；設定取原工具 config（無 config.json 時為範本），只覆寫 input_dir／output_dir。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    scripts, input_dir, output_dir = argv[1:4]
    sys.path.insert(0, scripts)
    from common import load_config  # type: ignore[import-not-found]
    from pipeline import run_multiformat  # type: ignore[import-not-found]

    cfg = dict(load_config(), input_dir=input_dir, output_dir=output_dir, recursive=True)
    logs: list[str] = []
    try:
        summary = run_multiformat(cfg, log=lambda level, msg: logs.append(f"{level} {msg}"))
    except Exception as exc:  # noqa: BLE001  原行為：未攔截的例外即回報
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return 1
    print(json.dumps({"summary": summary, "log": logs}, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
