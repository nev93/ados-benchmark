"""Determinism and verifier tests for the Phase 0 suite."""

from __future__ import annotations

import json

from ados_benchmark.paths import SUITE_PATH
from ados_benchmark.tasks import (
    DEFAULT_SEED,
    build_suite,
    last_answer,
    reference_answer,
    verify,
)


def test_generation_is_deterministic() -> None:
    first = build_suite(seed=DEFAULT_SEED)
    second = build_suite(seed=DEFAULT_SEED)
    assert first == second
    assert len(first) == 30
    families = {task["family"] for task in first}
    assert families == {"grid", "matrix", "logic", "jugs", "baba"}
    assert [task["id"] for task in first] == [
        f"{family}-{i:02d}"
        for family in ("grid", "matrix", "logic", "jugs", "baba")
        for i in range(6)
    ]


def test_different_seeds_differ() -> None:
    assert build_suite(seed=DEFAULT_SEED) != build_suite(seed=DEFAULT_SEED + 1)


def test_committed_suite_matches_generator() -> None:
    generated = build_suite(seed=DEFAULT_SEED)
    committed = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    assert [task["id"] for task in committed] == [task["id"] for task in generated]
    for expected, actual in zip(committed, generated, strict=True):
        assert expected["prompt"] == actual["prompt"]
        assert expected["solution"] == actual["solution"]
        assert expected["family"] == actual["family"]
        assert expected["meta"] == actual["meta"]


def test_verifiers_accept_reference_and_reject_wrong_answers() -> None:
    for task in build_suite(seed=DEFAULT_SEED):
        ref = reference_answer(task)
        assert verify(task, f"reasoning...\nANSWER: {ref}"), task["id"]
        assert not verify(task, "ANSWER: 0"), task["id"]
        assert not verify(task, "no answer here"), task["id"]
        assert not verify(task, ""), task["id"]


def test_last_answer_uses_the_final_line() -> None:
    text = "ANSWER: first\nworking\nANSWER:  **final**  "
    assert last_answer(text) == "final"
    assert last_answer("nothing") is None
    assert last_answer(None) is None
