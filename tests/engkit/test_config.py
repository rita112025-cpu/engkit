"""engkit.config：對照 dwg_batch_tool common.load_config／resolve（SEMANTIC_DIFFS C-1～C-5）。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from engkit import config

TEMPLATE = {"input_dir": "", "output_dir": "", "accoreconsole": "", "recursive": True}


def _write(path: Path, data: object, encoding: str = "utf-8") -> None:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding=encoding)


def test_prefers_config_json(project_tmp: Path) -> None:
    _write(project_tmp / "config.json", {"input_dir": "D:/真實"})
    _write(project_tmp / "config.example.json", TEMPLATE)
    assert config.load_config(project_tmp) == {"input_dir": "D:/真實"}


def test_falls_back_to_template_defaults(project_tmp: Path) -> None:
    _write(project_tmp / "config.example.json", TEMPLATE)
    cfg = config.load_config(project_tmp)
    assert cfg == TEMPLATE
    assert cfg["input_dir"] == "" and cfg["output_dir"] == ""


def test_missing_both_files_raises_with_original_message(project_tmp: Path) -> None:
    with pytest.raises(config.ConfigNotFoundError) as info:
        config.load_config(project_tmp)
    err = info.value
    assert isinstance(err, FileNotFoundError)
    assert err.exit_code == config.EXIT_ENV_MISSING == 3
    assert str(err) == (
        f"找不到設定檔：{project_tmp / 'config.json'}（也找不到 {project_tmp / 'config.example.json'}）。"
        "請複製 config.example.json 為 config.json 後再修改路徑。")


def test_explicit_path_is_used_as_is(project_tmp: Path) -> None:
    other = project_tmp / "子資料夾" / "my.json"
    other.parent.mkdir()
    _write(other, {"a": 1})
    _write(project_tmp / "config.json", {"a": 2})
    assert config.load_config(project_tmp, other) == {"a": 1}


def test_explicit_missing_path_raises_plain_file_not_found(project_tmp: Path) -> None:
    with pytest.raises(FileNotFoundError) as info:
        config.load_config(project_tmp, project_tmp / "nope.json")
    assert not isinstance(info.value, config.ConfigNotFoundError)


def test_bom_is_rejected_by_default_and_accepted_with_utf8_sig(project_tmp: Path) -> None:
    _write(project_tmp / "config.json", {"k": "值"}, encoding="utf-8-sig")
    with pytest.raises(json.JSONDecodeError):
        config.load_config(project_tmp)
    assert config.load_config(project_tmp, encoding="utf-8-sig") == {"k": "值"}


def test_config_is_never_written_back(project_tmp: Path) -> None:
    p = project_tmp / "config.json"
    _write(p, {"api_token": "secret", "input_dir": "x"})
    before = p.read_bytes()
    cfg = config.load_config(project_tmp)
    cfg["input_dir"] = "changed"
    assert p.read_bytes() == before


@pytest.mark.parametrize(("value", "expected_rel"), [
    ("output", "output"),
    ("中文 資料夾/out", "中文 資料夾/out"),
    ("", ""),
])
def test_resolve_path_relative_to_root(project_tmp: Path, value: str, expected_rel: str) -> None:
    assert config.resolve_path({"output_dir": value}, "output_dir", project_tmp) == project_tmp / expected_rel


def test_resolve_path_keeps_absolute(project_tmp: Path) -> None:
    absolute = project_tmp.anchor + "drawings"
    assert config.resolve_path({"input_dir": absolute}, "input_dir", project_tmp) == Path(absolute)


def test_resolve_path_missing_key_raises_key_error(project_tmp: Path) -> None:
    with pytest.raises(KeyError):
        config.resolve_path({}, "output_dir", project_tmp)
