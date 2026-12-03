"""Tests for A/B-ladder answer parsing and the official gold self-test."""

from __future__ import annotations

from fractions import Fraction

from ados_benchmark.grade import extract_answer, grade_one, load_keys, parse_num, self_test
from ados_benchmark.paths import KEYS_DIR


def test_extract_answer_takes_the_last_answer_line() -> None:
    text = "ANSWER: 1\nmore work\n**ANSWER:** `42`\n"
    assert extract_answer(text) == "42"
    assert extract_answer("no answer") is None
    assert extract_answer("ANSWER: $ \\boxed{7} $") == "7"


def test_parse_num_accepts_equivalent_rationals() -> None:
    assert parse_num("353.35") == parse_num("353.350") == parse_num("7067/20")
    assert parse_num("$1,234.5") == Fraction("1234.5")
    assert parse_num("not-a-number") is None


def test_grade_int_and_str_keys() -> None:
    int_key = {"kind": "int", "answer": "12"}
    assert grade_one(int_key, "ANSWER: 12", KEYS_DIR)[0] is True
    assert grade_one(int_key, "ANSWER: 12.0", KEYS_DIR)[0] is True
    assert grade_one(int_key, "ANSWER: 13", KEYS_DIR)[0] is False
    str_key = {"kind": "str", "answer": "09:05"}
    assert grade_one(str_key, "ANSWER: 9:05", KEYS_DIR)[0] is True
    assert grade_one(str_key, "ANSWER: 09:06", KEYS_DIR)[0] is False


def test_gold_outputs_pass_and_junk_fails() -> None:
    gold_ok, junk_ok = self_test(KEYS_DIR, verbose=False)
    assert gold_ok == 30
    assert junk_ok == 0


def test_load_keys_has_thirty_tasks() -> None:
    keys = load_keys(KEYS_DIR)
    assert len(keys) == 30
    assert "tier1/task1" in keys and "tier5/task6" in keys
