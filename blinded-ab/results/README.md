# Published artefacts for the confirmatory run

## `gemini-neon-high/` (gemini-4-neon, AI Studio web UI)

The confirmatory set is 12 tier 1–2 tasks, two conditions, one seed, 24 outputs. Model: gemini-4-neon in the AI Studio web UI, thinking High, max output 1048576, Search grounding off, a fresh chat for each call. Token counts and latency were not logged. Tiers 3–5 have not yet been run.

Included: `results.md`, `results.json`, `audit.log`, frozen `scores.json` and its SHA-256 (`scores.frozen.sha256`, plus an OpenTimestamps `.ots` request), `task_manifest.json`, the pre-registration `config.used.json`, the unblinded `schedule.sealed.json`, and grader-visible `anon/` records (opaque id, task id, extracted answer line only).

Not included: raw model outputs, the browser queue (which holds the system prompts used for each call), redacted full-text reasoning (`anon_full/`), and operator notes. Those may echo the system prompt under test, which is not part of this repository.
