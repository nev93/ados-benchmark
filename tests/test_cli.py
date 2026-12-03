"""Smoke tests for the argparse CLI and compatibility shims."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from ados_benchmark.cli import main
from ados_benchmark.paths import REPO_ROOT, SUITE_PATH


def test_cli_help() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "ados_benchmark", "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "generate" in proc.stdout and "run" in proc.stdout and "grade" in proc.stdout
    assert "efficiency" in proc.stdout


def test_cli_version() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "ados_benchmark", "--version"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "ados-benchmark" in proc.stdout


def test_generate_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "suite.json"
    assert main(["generate", "--out", str(out)]) == 0
    generated = json.loads(out.read_text(encoding="utf-8"))
    committed = json.loads(SUITE_PATH.read_text(encoding="utf-8"))
    assert [t["id"] for t in generated] == [t["id"] for t in committed]
    assert [t["solution"] for t in generated] == [t["solution"] for t in committed]


def test_tasks_shim_main() -> None:
    proc = subprocess.run(
        [sys.executable, "tasks.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "30 tasks OK" in proc.stdout


def test_cli_efficiency_help() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "ados_benchmark", "efficiency", "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "prices" in proc.stdout
    assert "inputs" in proc.stdout
