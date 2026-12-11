"""Golden file 快照與比對工具（parity 測試用）。

快照格式為 UTF-8 JSON（縮排 2、保留中文），內容由呼叫端決定，
通常為 ``{"exit_code": int, "stdout": [行...], "files": {...}}``。

更新快照：``pytest tests/parity --update-golden``，或設環境變數 ``ENGKIT_UPDATE_GOLDEN=1``。
未更新模式下，快照不存在即失敗（不自動建立），避免把錯誤輸出悄悄存成基準。
"""
from __future__ import annotations

import difflib
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

GOLDEN_ROOT = Path(__file__).resolve().parent / "golden"
UPDATE_ENV = "ENGKIT_UPDATE_GOLDEN"


class GoldenMismatch(AssertionError):
    """實際輸出與 golden 快照不同；訊息含逐行 diff。"""


def golden_path(tool: str, name: str) -> Path:
    """回傳 ``tests/parity/golden/<tool>/<name>.json``。

    Args:
        tool: 工具目錄名（如 ``scada_rack_dynamo``）。
        name: 快照名稱（不含副檔名）。
    """
    return GOLDEN_ROOT / tool / f"{name}.json"


def _dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def assert_matches_golden(tool: str, name: str, actual: Any, update: bool = False) -> None:
    """比對 ``actual`` 與 golden 快照；``update`` 為真時改為寫入快照。

    Args:
        tool: 工具目錄名。
        name: 快照名稱。
        actual: 可 JSON 序列化的實際輸出。
        update: 為真（或環境變數 ENGKIT_UPDATE_GOLDEN=1）時覆寫快照。

    Raises:
        GoldenMismatch: 快照不存在或內容不同。
    """
    path = golden_path(tool, name)
    text = _dump(actual)
    if update or os.environ.get(UPDATE_ENV) == "1":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return
    if not path.is_file():
        raise GoldenMismatch(f"找不到 golden 快照：{path}（以 --update-golden 建立）")
    expected = path.read_text(encoding="utf-8")
    if expected != text:
        diff = "".join(difflib.unified_diff(
            expected.splitlines(keepends=True), text.splitlines(keepends=True),
            fromfile=f"golden/{tool}/{name}.json", tofile="actual"))
        raise GoldenMismatch(f"golden 差異（{tool}/{name}）：\n{diff}")


@dataclass(frozen=True)
class RunResult:
    """子行程執行結果；stdout 已解碼為 UTF-8 並拆行。"""

    exit_code: int
    stdout: list[str]
    stderr: list[str]


def run_script(script: Path, args: list[str], cwd: Path, timeout: float = 120.0,
               extra_env: dict[str, str] | None = None) -> RunResult:
    """以目前的 Python 執行原工具腳本，強制 UTF-8 輸出以免 cp950 主控台影響快照。

    Args:
        script: 原工具腳本路徑（唯讀使用，不修改）。
        args: 命令列引數。
        cwd: 工作目錄。
        timeout: 秒數上限。
        extra_env: 額外環境變數（例如以 PYTHONPATH 模擬缺少套件）。

    Returns:
        RunResult：exit code 與逐行 stdout/stderr（不含行尾）。
    """
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    env.update(extra_env or {})
    proc = subprocess.run([sys.executable, str(script), *args], cwd=cwd, env=env,
                          capture_output=True, timeout=timeout, check=False)
    return RunResult(proc.returncode,
                     proc.stdout.decode("utf-8").splitlines(),
                     proc.stderr.decode("utf-8").splitlines())


def normalize(lines: list[str], replacements: dict[str, str]) -> list[str]:
    """把環境相關字串（暫存路徑等）換成固定佔位符，例如 ``{str(tmp): "<TMP>"}``。

    取代依鍵長度由長到短進行，避免短路徑先被替換而破壞長路徑。
    """
    keys = sorted(replacements, key=len, reverse=True)
    out = []
    for line in lines:
        for k in keys:
            line = line.replace(k, replacements[k])
        out.append(line)
    return out
