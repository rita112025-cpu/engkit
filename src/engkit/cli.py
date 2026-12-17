"""統一 CLI：``engkit validate|report|hash|env-check``。

``validate``／``report``／``env-check`` 以子行程執行工具原本的腳本（同一個 Python 直譯器），
stdout／stderr 與 exit code 原樣轉出，工具行為不變；``hash`` 由 engkit 自行實作。

Exit code：
    0 成功；1 資料錯誤（含 ``--force`` 輸出了標示錯誤的報表）；
    2 用法錯誤（未知子命令或工具、工具不支援該子命令）；3 環境缺失（找不到工具腳本，或工具自身回報 3）。
    轉發的子命令一律回傳工具自身的 exit code（決策 D-16）。
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from engkit.config import EXIT_DATA_ERROR, EXIT_ENV_MISSING, EXIT_OK
from engkit.hashing import sha256_file

EXIT_USAGE = 2
TOOLS_ENV = "ENGKIT_TOOLS_DIR"


@dataclass(frozen=True)
class ToolSpec:
    """一個工具在 CLI 中的對應：所在資料夾（相對工具根）與各子命令的腳本（相對工具資料夾）。"""

    folder: str
    scripts: dict[str, str] = field(default_factory=dict)


TOOLS: dict[str, ToolSpec] = {
    "dwg-batch-tool": ToolSpec("dwg_batch_tool", {"env-check": "scripts/env_check.py"}),
    "scada-racks": ToolSpec("scada_rack_dynamo", {"validate": "validate_racks.py",
                                                   "report": "report_racks.py"}),
}


def tools_dir() -> Path:
    """工具根資料夾：環境變數 ``ENGKIT_TOOLS_DIR``，否則為本 repo 的 ``tools``（editable 安裝）。"""
    override = os.environ.get(TOOLS_ENV)
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[2] / "tools"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="engkit", description="工程工具共用核心的統一命令列")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("validate", help="驗證工具的輸入資料")
    p.add_argument("tool")
    p.add_argument("input")
    p = sub.add_parser("report", help="產生工具報表")
    p.add_argument("tool")
    p.add_argument("input")
    p.add_argument("--out", help="輸出資料夾（預設沿用工具自身預設）")
    p.add_argument("--force", action="store_true", help="資料有錯誤仍輸出，報表會標示，exit code 仍為 1")
    p = sub.add_parser("hash", help="計算檔案 SHA-256（唯讀）")
    p.add_argument("files", nargs="+")
    p = sub.add_parser("env-check", help="檢查工具執行環境")
    p.add_argument("tool")
    return parser


def _hash(files: Sequence[str]) -> int:
    failed = False
    for name in files:
        try:
            digest = sha256_file(Path(name))
        except OSError as exc:
            failed = True
            print(f"[錯誤] 無法讀取 {name}: {type(exc).__name__}: {exc}", file=sys.stderr)
            continue
        print(f"{digest}  {name}")
    return EXIT_DATA_ERROR if failed else EXIT_OK


def _forward(command: str, tool: str, args: Sequence[str]) -> int:
    spec = TOOLS.get(tool)
    if spec is None:
        print(f"未知的工具：{tool}（可用：{'、'.join(sorted(TOOLS))}）", file=sys.stderr)
        return EXIT_USAGE
    rel = spec.scripts.get(command)
    if rel is None:
        print(f"{tool} 不支援 {command}（支援：{'、'.join(sorted(spec.scripts))}）", file=sys.stderr)
        return EXIT_USAGE
    script = tools_dir() / spec.folder / rel
    if not script.is_file():
        print(f"找不到工具腳本：{script}（可用環境變數 {TOOLS_ENV} 指定工具資料夾）", file=sys.stderr)
        return EXIT_ENV_MISSING
    sys.stdout.flush()
    return subprocess.run([sys.executable, str(script), *args], check=False).returncode


def main(argv: Sequence[str] | None = None) -> int:
    """執行 CLI。

    Args:
        argv: 引數（不含程式名）；None 時取 ``sys.argv[1:]``。

    Returns:
        exit code（見模組說明）。
    """
    try:
        args = _build_parser().parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else EXIT_USAGE
    if args.command == "hash":
        return _hash(args.files)
    if args.command == "validate":
        return _forward("validate", args.tool, [args.input])
    if args.command == "report":
        extra = [args.input]
        if args.out is not None:
            extra += ["--out", args.out]
        if args.force:
            extra.append("--force")
        return _forward("report", args.tool, extra)
    return _forward("env-check", args.tool, [])


if __name__ == "__main__":
    sys.exit(main())
