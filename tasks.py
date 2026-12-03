"""Compatibility shim. Prefer `ados_benchmark.tasks` in new code."""

from ados_benchmark.paths import SUITE_PATH
from ados_benchmark.tasks import *  # noqa: F403
from ados_benchmark.tasks import (
    DEFAULT_SEED,
    reference_answer,
    verify,
    write_suite,
)

if __name__ == "__main__":
    suite = write_suite(SUITE_PATH, seed=DEFAULT_SEED)
    failed = [
        task["id"]
        for task in suite
        if not verify(task, "ANSWER: " + reference_answer(task))
        or verify(task, "ANSWER: 0")
        or verify(task, "no answer")
    ]
    if failed:
        raise SystemExit(f"self-test failed: {failed}")
    print(len(suite), "tasks OK;", [(t["id"], t["meta"]) for t in suite])
