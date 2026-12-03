"""Compatibility shim. Prefer `python -m ados_benchmark analyze`."""

from ados_benchmark.analyze import *  # noqa: F403
from ados_benchmark.analyze import main

if __name__ == "__main__":
    raise SystemExit(main())
