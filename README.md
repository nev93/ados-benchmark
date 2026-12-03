# ados-benchmark

Seeded reasoning tasks and matched-condition A/B evaluation of a structured system prompt (ADOS v1.0) against simpler baselines.

The ADOS prompt itself is **not** in this repository. See [prompts/README.md](prompts/README.md) if you want to add it locally.

Michał Łacina — [GitHub](https://github.com/nev93) · [LinkedIn](https://www.linkedin.com/in/michallacina)

## Results

- A matched-condition run of the **30-task Phase 0 suite** (no system prompt, structured chain-of-thought, a short “discovery” baseline, a length-matched control, and ADOS) scored **100% in every condition**. The suite could not separate the prompts. The per-item table from that run is not in this checkout ([results/README.md](results/README.md)).
- A **harder 30-task ladder** (`ab-ladder/`) was built to break that ceiling. A blinded A/B evaluation of ADOS vs a length-matched control, on the **12 tasks in tiers 1–2 with one seed** (24 outputs; not the full 30-task ladder), was run by hand in the AI Studio web UI on **gemini-4-neon** (thinking High, max output 1048576, Search grounding off; a fresh chat for each call). Token counts and latency were not logged. ADOS scored **100% (12/12; task-bootstrap 95% CI 100.0–100.0%)**; the control scored **100% (12/12; 100.0–100.0%)**. The primary paired difference (ADOS − control) was **0.0 percentage points** (CI +0.0 to +0.0; two-sided sign-flip p = 1.000; 12 ties). This is a **ceiling result** on these 12 tasks: both conditions solved every item, so they did not differ and the ladder's easier tiers did not separate the prompts on this model. Tiers 3–5 have not yet been run. Protocol, frozen scores, and the table are in [`blinded-ab/results/gemini-neon-high/`](blinded-ab/results/gemini-neon-high/).

No other scores are claimed here.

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
