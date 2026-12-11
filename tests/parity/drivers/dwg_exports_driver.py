"""以子行程呼叫 dwg_batch_tool 的報表輸出（analyze_dxf、find_scada、layerstd），輸出 JSON（parity 用）。

用法：python dwg_exports_driver.py <工具根目錄> <dxf 檔或 - 表示沒有 DXF> <工作資料夾>
在 <工作資料夾>/out/dxf 放入 DXF（或留空），依序執行三個輸出步驟，stdout 最後一行為 JSON。
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any


def main(argv: list[str]) -> int:
    tool, dxf_arg, work_arg = argv[1:4]
    scripts = Path(tool) / "scripts"
    sys.path.insert(0, str(scripts))
    import analyze_dxf  # type: ignore[import-not-found]
    import find_scada  # type: ignore[import-not-found]
    import layerstd  # type: ignore[import-not-found]
    from common import load_config  # type: ignore[import-not-found]

    work = Path(work_arg)
    out = work / "out"
    (out / "dxf").mkdir(parents=True)
    if dxf_arg != "-":
        shutil.copyfile(dxf_arg, out / "dxf" / "drawing.dxf")
    cfg = dict(load_config(), input_dir=str(work / "in"), output_dir=str(out))
    quiet: Any = lambda level, msg: None  # noqa: E731

    result: dict[str, Any] = {
        "analyze": analyze_dxf.run(cfg, log=quiet),
        "find_scada": find_scada.run(cfg, log=quiet),
    }
    std = layerstd.load_standard(Path(tool) / "samples" / "layer_standard.csv")
    summaries, details = [], []
    for p in sorted((out / "dxf").glob("*.dxf")):
        summary, rows = layerstd.check_file(p, std)
        summaries.append(summary)
        details.extend(rows)
    paths = layerstd.write_reports(out / "layer", summaries, details, "layer_standard.csv")
    result["layerstd"] = {k: Path(v).name for k, v in paths.items()}
    print(json.dumps(result, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
