"""Filesystem locations in a source checkout of this repository."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SUITE_PATH = REPO_ROOT / "suite.json"
PROMPTS_DIR = REPO_ROOT / "prompts"
LADDER_DIR = REPO_ROOT / "ab-ladder"
BLINDED_DIR = REPO_ROOT / "blinded-ab"
KEYS_DIR = LADDER_DIR / "keys"
