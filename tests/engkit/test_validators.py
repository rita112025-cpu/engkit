"""engkit.validators：對照 scada-rack-dynamo validate_racks 的分類與 exit code（SEMANTIC_DIFFS V-1～V-6）。"""
from __future__ import annotations

import pytest

from engkit import validators
from engkit.config import EXIT_DATA_ERROR, EXIT_OK
from engkit.validators import ERROR, WARNING, Issue


def test_level_labels_are_verbatim() -> None:
    assert (ERROR, WARNING) == ("錯誤", "警告")


def test_issue_fields_and_order() -> None:
    issue = Issue(ERROR, "R-01", "寬mm", "尺寸須為正數")
    assert issue._fields == ("level", "code", "column", "message")
    assert tuple(issue) == ("錯誤", "R-01", "寬mm", "尺寸須為正數")


@pytest.mark.parametrize(("text", "expected"), [
    ("600", 600.0), ("-5", -5.0), ("0", 0.0), ("6e2", 600.0), ("+45", 45.0),
    (" 600 ", 600.0), ("1_000", 1000.0), ("６００", 600.0),   # float() 既有行為（V-3），照收
])
def test_parse_finite_accepts_what_float_accepts(text: str, expected: float) -> None:
    assert validators.parse_finite(text) == expected


@pytest.mark.parametrize("text", ["", "abc", "六百", "90度", "inf", "-inf", "nan", "NaN", "1e999"])
def test_parse_finite_rejects_non_numbers_and_non_finite(text: str) -> None:
    assert validators.parse_finite(text) is None


def test_count_levels_treats_every_non_error_as_warning() -> None:
    issues = [Issue(ERROR, "a", "", ""), Issue(WARNING, "b", "", ""), Issue(WARNING, "c", "", "")]
    assert validators.count_levels(issues) == (1, 2)
    assert validators.count_levels([]) == (0, 0)


def test_exit_code_errors_only() -> None:
    assert validators.exit_code([]) == EXIT_OK
    assert validators.exit_code([Issue(WARNING, "", "", "")] * 5) == EXIT_OK
    assert validators.exit_code([Issue(WARNING, "", "", ""), Issue(ERROR, "", "", "")]) == EXIT_DATA_ERROR


def test_custom_error_level_for_other_vocabularies() -> None:
    """dwg layerstd 用英文 'error'/'warning'；以參數顯式化，不改寫其字串。"""
    issues = [Issue("error", "", "", ""), Issue("warning", "", "", "")]
    assert validators.count_levels(issues, error_level="error") == (1, 1)
    assert validators.exit_code(issues, error_level="error") == EXIT_DATA_ERROR
    assert validators.exit_code(issues) == EXIT_OK   # 預設「錯誤」不會誤判英文 error


def test_duplicate_key_is_casefold_and_strip() -> None:
    assert validators.duplicate_key("  R-01 ") == validators.duplicate_key("r-01") == "r-01"
    assert validators.duplicate_key("STRASSE") == validators.duplicate_key("straße")
    assert validators.duplicate_key("   ") == ""
