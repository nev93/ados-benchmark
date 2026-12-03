# Published artefacts for the confirmatory run

## `gemini-neon-high/` (gemini-4-neon)

The confirmatory set is 12 tier 1–2 tasks, two conditions, one seed, 24 outputs. Model: gemini-4-neon, thinking High, max output 1048576, Search grounding off; one independent call per item. Token counts and latency were not logged. Tiers 3–5 are in progress (pre-registered 3 Dec 2026); nothing has been graded or unblinded.

Included: `results.md`, `results.json`, `audit.log`, frozen `scores.json` and its SHA-256 (`scores.frozen.sha256`, plus an OpenTimestamps `.ots` request), `task_manifest.json`, the pre-registration `config.used.json`, the unblinded `schedule.sealed.json`, and grader-visible `anon/` records (opaque id, task id, extracted answer line only).

Not included: raw model outputs, the per-call prompt packages (which hold the system prompts used for each call), redacted full-text reasoning (`anon_full/`), and operator notes. Those may echo the system prompt under test, which is not part of this repository.
