"""Compatibility shim. Prefer `python -m ados_benchmark.efficiency`."""

from ados_benchmark.efficiency import *  # noqa: F403
from ados_benchmark.efficiency import main

if __name__ == "__main__":
    raise SystemExit(main())
