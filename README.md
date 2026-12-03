# ados-benchmark

Seeded reasoning tasks and matched-condition A/B evaluation of a structured system prompt (ADOS v1.0) against simpler baselines.

The ADOS prompt itself is **not** in this repository. See [prompts/README.md](prompts/README.md) if you want to add it locally.

Michał Łacina — [GitHub](https://github.com/nev93) · [LinkedIn](https://www.linkedin.com/in/michallacina)

## Results

- A matched-condition run of the **30-task Phase 0 suite** (no system prompt, structured chain-of-thought, a short “discovery” baseline, a length-matched control, and ADOS) scored **100% in every condition**. The suite could not separate the prompts. The per-item table from that run is not in this checkout ([results/README.md](results/README.md)).
- A **harder 30-task ladder** (`ab-ladder/`) was built to break that ceiling. A blinded A/B evaluation of ADOS vs a length-matched control, on the **12 tasks in tiers 1–2 with one seed** (24 outputs; not the full 30-task ladder), was run by hand in the AI Studio web UI on **gemini-4-neon** (thinking High, max output 1048576, Search grounding off; a fresh chat for each call). Token counts and latency were not logged. ADOS scored **100% (12/12; task-bootstrap 95% CI 100.0–100.0%)**; the control scored **100% (12/12; 100.0–100.0%)**. The primary paired difference (ADOS − control) was **0.0 percentage points** (CI +0.0 to +0.0; two-sided sign-flip p = 1.000; 12 ties). This is a **ceiling result** on these 12 tasks: both conditions solved every item, so they did not differ and the ladder's easier tiers did not separate the prompts on this model. Tiers 3–5 have not yet been run. Protocol, frozen scores, and the table are in [`blinded-ab/results/gemini-neon-high/`](blinded-ab/results/gemini-neon-high/).

No other scores are claimed here.

## Roadmap

Status as of 3 Dec 2026. Each item is ticked only in the commit that adds its artefact, and that commit is linked from the item. Dates are targets. If one is missed, the item stays unticked and a note is added. It is not silently re-dated.

### Done

- [x] **Seeded task suite with deterministic verifiers.** 30 Phase 0 tasks across 5 families (`suite.json`, seed `20261130`); generation determinism is tested.
- [x] **Five-tier, 30-task ladder** (`ab-ladder/`). Every answer key is checked by two independent computations. Bug-fix tasks are graded by running 500 hidden tests.
- [x] **Blinded A/B protocol and runner** (`blinded-ab/`). Per-call opaque IDs, a sealed condition schedule, scores hashed before unblinding, an OpenTimestamps stamp, and a blinding-leakage audit.
- [x] **Tiers 1–2 confirmatory run** on gemini-4-neon. Ceiling result, 12/12 vs 12/12; see [Results](#results).
- [x] **Tiers 3–5 pre-registered, 3 Dec 2026.** The config, task manifest and sealed schedule were hashed before any scored call (the schedule covers the full ladder, one seed; the 36 tier 3–5 calls are queued). The hashes are in `blinded-ab/results/gemini-neon-high-t345/audit.log`, and the config is alongside it. The run is in progress.
- [x] **Efficiency tooling**: `ados-benchmark efficiency` reports tokens, latency, cost per correct answer and accuracy per 1k tokens, each with task-bootstrap 95% CIs.

### Milestones

| Target | Milestone | Deliverable and acceptance test |
|---|---|---|
| 5 Dec 2026 | [ ] **One-command reproduction** | `ados-benchmark reproduce` regenerates the suite and ladder byte-identically, checks the task-manifest hashes, runs the grader self-test, then re-grades the published `anon/` records and checks that the `scores.json` SHA-256 matches the logged frozen hash. The check is part of the test suite. |
| 6 Dec 2026 | [ ] **Data-integrity and contamination audit** | Report in `results/audit.md`. (1) Uniqueness and near-duplicate rates of generated instances across 10,000 seeds per slot. (2) Heuristic and format-only baselines per tier, such as the greedy scheduler and answer-prior guessers, so that an accuracy figure can be read against a floor. (3) A statement of what the public answer keys do and do not allow. |
| 8 Dec 2026 | [ ] **Tiers 3–5 blinded confirmatory result** | Run completed by the pre-registered protocol (complete seed block only). Scores are frozen and hashed before unblinding. Reported: ADOS vs control, accuracy by tier, task-bootstrap CI, sign-flip test, and a ceiling/floor flag. A pooled 30-task analysis is reported as secondary and exploratory. Nulls and ceilings are reported as such. |
| 9 Dec 2026 | [ ] **Inference-efficiency report (gemini-4-neon)** | `results/efficiency.md` for the 36 tier 3–5 calls (ADOS vs control, one seed), built from the per-call prompt tokens, output tokens and response time recorded for each call. Reported per condition: tokens and seconds per solved task, accuracy per 1k tokens, cost per correct answer (hypothetical API prices, labelled as such), and task-bootstrap 95% CIs. Tiers 1–2 were not logged and are listed as such; no figures are estimated for them. |
| 9 Dec 2026 | [ ] **Pre-registration of the ladder-v2 study** | `PREREG-v2.md`: hypotheses, primary and secondary endpoints, analysis plan, a simulation-based power analysis (tasks and seeds needed for a given effect size), stopping rules, and the SHA-256 commitment to a held-out generator seed. The file is hashed and timestamped before the v2 set is generated. The seed is revealed when the v2 study reports. |
| 10 Dec 2026 | [ ] **Ladder v2 generator** | Instance-indexed generator: at least 150 tasks (target 300), each key verified by two independent computations. A structural difficulty measure (e.g. reference-solver search effort and constraint count) is reported per slot, with a check that it increases with tier. |
| 12 Dec 2026 | [ ] **v0.2.0 release** | Tagged release with a changelog, `CITATION.cff`, a passing test suite, and the README results section updated from the artefacts above. |
| by 15 Jan 2027 | [ ] **PLE agent-harness write-up** | The agent harness for Google's Physical-Engineering's Last Exam on Kaggle is published after the competition closes on 6 Jan 2027: design, ablations and telemetry. It is private until then. |

### Scope notes

- The public answer keys mean the ladder is **not** a hidden test set. v2 uses a committed, later-revealed seed for that reason.
- Everything above is a measurement of one prompt against a length-matched control. No claim is made beyond the models and tasks actually run.

## What’s in the repo

| Path | Role |
|---|---|
| `ados_benchmark/` | Installable package: task generator, verifiers, model runner, analysis, ladder grader, CLI |
| `tasks.py`, `run.py`, `analyze.py`, `ab-ladder/grade.py` | Thin shims for the same entry points |
| `suite.json` | The committed 30-task Phase 0 suite (seed `20261130`, 6 tasks in each of 5 families) |
| `ab-ladder/` | Harder 5-tier ladder, generator, and graders |
| `blinded-ab/` | Blinded A/B protocol, runner, and the confirmatory run reported above |
| `prompts/` | Bundled baselines (`cot`, `discovery`, length-matched `control`). ADOS is opt-in. |

Phase 0 families: ARC-style grids, Mensa-style matrix rules, 4-house logic puzzles, water-jug planning, and a small rule-break grid world. Every item has a deterministic verifier.

## How to run

Needs Python 3.11+.

```bash
python -m pip install -e ".[dev]"
python -m ados_benchmark generate          # rewrite suite.json and self-test verifiers
pytest                                     # generation determinism + graders
ruff check . && ruff format --check .
```

Call models (API keys from the environment only, never from a file in the repo):

```bash
export OPENAI_API_KEY=...                  # or XAI_ / OPENROUTER_ / TOGETHER_ / ANTHROPIC_API_KEY
python -m ados_benchmark run --models openai:<model> --conds base cot discovery control
python -m ados_benchmark analyze results.jsonl
```

Add `ados` to `--conds` only after placing `prompts/ados.txt`. Supported prefixes: `ollama:`, `openai:`, `xai:`, `openrouter:`, `together:`, `anthropic:`.

Grade ladder outputs (`DIR` contains `tier{N}/task{M}.txt`):

```bash
python -m ados_benchmark grade --self-test
python -m ados_benchmark grade DIR_A DIR_B --names control ados
```

The same commands work as `ados-benchmark …` once the package is installed, or via the shims (`python tasks.py`, `python run.py`, `python ab-ladder/grade.py`).

## Inference efficiency

`ados-benchmark efficiency` (or `python -m ados_benchmark.efficiency`) reads a results JSONL from `ados-benchmark run`, or an unblinded `blinded-ab` run directory, and reports per condition: accuracy, tokens and wall-clock latency per solved task, estimated cost per correct answer, and accuracy per 1k tokens, each with a task-level bootstrap 95% CI. Optional filters (`--conds`, `--seeds`, `--max-tier`) select a subset of records. The tool does not open a sealed blinding schedule.

Token counts are taken from the runner logs (`tok_in`, `tok_out`, `secs`) when present. If a record has no counts, they are estimated with `tiktoken` (`cl100k_base`) when that package is installed, otherwise a 4-characters-per-token heuristic, and the table says so. Actual cost uses a configurable USD-per-1M-token price table (`--prices`); local Ollama is $0. `--hypothetical-prices` adds a clearly labelled hypothetical API-cost column; it is not a bill.

```bash
ados-benchmark efficiency results.jsonl -o efficiency.md
```

No efficiency figures are published yet. The gemini-4-neon confirmatory run was executed in the AI Studio web UI, which did not log token counts or latency, and those values were not estimated. See [results/efficiency.md](results/efficiency.md).

## Licence

MIT License, Copyright (c) 2026 Michał Łacina. See `LICENSE`.

This project is not affiliated with Kaggle or Google. It does not contain PLE task data.
