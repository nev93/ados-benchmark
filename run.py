"""Compatibility shim. Prefer `python -m ados_benchmark run`."""

from ados_benchmark.run import *  # noqa: F403
from ados_benchmark.run import main

if __name__ == "__main__":
    raise SystemExit(main())
