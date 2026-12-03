#!/usr/bin/env python3
"""Compatibility shim. Prefer `python -m ados_benchmark grade`.

usage:
  python3 grade.py DIR_A [DIR_B] [--names A B] [--keys keys] [--json out.json] [--verbose]
  python3 grade.py --self-test
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running this file without installing the package.
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from ados_benchmark.grade import (  # noqa: E402
    extract_answer,
    grade_dir,
    grade_one,
    load_keys,
    main,
    report,
    self_test,
)

__all__ = [
    "extract_answer",
    "grade_dir",
    "grade_one",
    "load_keys",
    "main",
    "report",
    "self_test",
]

if __name__ == "__main__":
    raise SystemExit(main())
