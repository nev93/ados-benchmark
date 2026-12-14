# ados-benchmark

I test whether changing a prompt changes which problems a model can solve. ADOS asks the model to test the rule its plan depends on before spending time searching for a solution.

## Verify the matched run

From a clean checkout, run this from the repository root with Python 3.11+:

```sh
python blinded-ab/replay_public_scores.py
```

**Expected:** ADOS 12/12, length-matched control 12/12. The script regrades 24 saved answers and verifies the frozen score hash. No API key, model access, or package installation is required.

The tasks did not distinguish the prompts. This check verifies the archived scores, not a fresh run: the ADOS prompt and full responses are withheld. [Protocol](blinded-ab/PROTOCOL.md) · [Answer records, hashes, and results](blinded-ab/results/gemini-neon-high/).

## Separate puzzle replay

On a [frozen Baba Is You benchmark](research-ledger/baba-neon-strict.md), both Neon High setups won on independent replay: **459 moves with ADOS and 556 without it**. Stock Neon submitted sooner in these runs. One run per setup cannot establish a prompt effect; a stock Carbon timeout is a different-model comparison.

**Earlier exploratory runs:** see the [original Baba case study](research-ledger/baba-neon.md) for conditional routes and why they were not counted under the strict rules.

The ADOS prompt itself is **not** in this repository. See [prompts/README.md](prompts/README.md) if you want to add it locally.

Michał Łacina — [GitHub](https://github.com/nev93) · [LinkedIn](https://www.linkedin.com/in/michal-lacina-865451429)

## Results

[Research-challenge ledger](research-ledger/): run times, evidence grades, and public research sources. Exploratory runs are kept separate from the matched ladder.

- A matched-condition pilot of the **Phase 0 suite** on Kaggle Community Benchmarks (no system prompt, structured chain-of-thought, a short “discovery” baseline, a length-matched control, and ADOS) scored **100% in every condition**. The suite could not separate the prompts. The per-item table and model names from that pilot are not in this checkout ([results/README.md](results/README.md)), so treat it as a documented observation, not a published result.
- A **harder 30-task ladder** (`ab-ladder/`) was built to break that ceiling. A blinded A/B evaluation of ADOS vs a length-matched control, on the **12 tasks in tiers 1–2 with one seed** (24 outputs; not the full 30-task ladder), was run against **gemini-4-neon** (thinking High, max output 1048576, Search grounding off; one independent call per item). Token counts and latency were not logged. ADOS scored **100% (12/12; task-bootstrap 95% CI 100.0–100.0%)**; the control scored **100% (12/12; 100.0–100.0%)**. The primary paired difference (ADOS − control) was **0.0 percentage points** (CI +0.0 to +0.0; two-sided sign-flip p = 1.000; 12 ties). This is a **ceiling result** on these 12 tasks: both conditions solved every item, so they did not differ and the ladder's easier tiers did not separate the prompts on this model. The repository contains no graded tier 3–5 results. Protocol, frozen scores, and the table are in [`blinded-ab/results/gemini-neon-high/`](blinded-ab/results/gemini-neon-high/).

No other confirmatory ladder scores are claimed here.

### How the runs were done

- **Manual runs, one model, one seed.** Both confirmatory runs were executed by hand in the Google AI Studio web chat (gemini-4-neon, thinking High, Search grounding off), one fresh chat per call, with no API. The web UI does not accept a sampling seed, so "seed 1" labels the schedule block, not a sampling seed.
- **Logging.** Tiers 1–2 logged no token counts or response times. For tiers 3–5, prompt and output tokens and response time are copied from the UI into each call's `meta.json` when the UI shows them.
- **What is withheld.** The ADOS prompt text and the full raw outputs are not published (outputs can quote the prompt). The control prompt, the task files, the grader-visible `ANSWER:` records, the frozen scores and the hashes are published.
- **Public answer keys.** The ladder is not a hidden test set (see Scope notes).
- **Timestamps.** See [TIMESTAMPS.md](TIMESTAMPS.md) for what the OpenTimestamps proofs do and do not show.

## What exists today

- **Seeded task suite with deterministic verifiers.** 30 Phase 0 tasks across 5 families (`suite.json`, seed `20261130`); generation determinism is tested.
- **Five-tier, 30-task ladder** (`ab-ladder/`). Every answer key is checked by two independent computations. Bug-fix tasks are graded by running 500 hidden tests.
- **Blinded A/B protocol and runner** (`blinded-ab/`). Per-call opaque IDs, a sealed condition schedule, scores hashed before unblinding, an OpenTimestamps stamp, and a blinding-leakage audit.
- **Tiers 1–2 archived result** on gemini-4-neon: [regrade the saved answers](#verify-the-matched-run).
- **Efficiency tooling**: `ados-benchmark efficiency` reports tokens, latency, cost per correct answer and accuracy per 1k tokens, each with task-bootstrap 95% CIs.

### Protocol only: tiers 3–5

- **Tiers 3–5, pre-registered 3 Dec 2026.** The config, task manifest and sealed schedule were hashed before any scored call (the schedule covers the full ladder, one seed; the 36 tier 3–5 calls are queued). The hashes are in `blinded-ab/results/gemini-neon-high-t345/audit.log`, and the config is alongside it. The committed files establish the prepared block, not completed calls or results.

## Pending milestones

The dates below are original targets, not claims that a run is currently underway. Each item is ticked only in the commit that adds its artefact. Dates are targets; a missed date stays unticked with a note, not silently re-dated. Later work is in [ROADMAP.md](ROADMAP.md).

| Target | Milestone | Deliverable and acceptance test |
|---|---|---|
| 8 Dec 2026 | [ ] **Tiers 3–5 blinded confirmatory result** | Run completed by the pre-registered protocol (complete seed block only). Scores are frozen and hashed before unblinding. Reported: ADOS vs control, accuracy by tier, task-bootstrap CI, sign-flip test, and a ceiling/floor flag. A pooled 30-task analysis is reported as secondary and exploratory. Nulls and ceilings are reported as such. |
| 9 Dec 2026 | [ ] **Inference-efficiency report (gemini-4-neon)** | `results/efficiency.md` for the 36 tier 3–5 calls (ADOS vs control, one seed), built from the per-call prompt tokens, output tokens and response time recorded for each call. Reported per condition: tokens and seconds per solved task, accuracy per 1k tokens, cost per correct answer (hypothetical API prices, labelled as such), and task-bootstrap 95% CIs. Tiers 1–2 were not logged and are listed as such; no figures are estimated for them. |
| 12 Dec 2026 | [ ] **v0.2.0 release** | Tagged release with a changelog, `CITATION.cff`, a passing test suite, and the README results section updated from the artefacts above. |

## Scope notes

- The public answer keys mean the ladder is **not** a hidden test set. v2 uses a committed, later-revealed seed for that reason.
- The ladder’s prompt comparison holds the model fixed and uses a length-matched control. The Baba case study reports separate runs on a frozen task. Neither generalizes beyond the models and tasks tested.

## What’s in the repo

| Path | Role |
|---|---|
| `ados_benchmark/` | Installable package: task generator, verifiers, model runner, analysis, ladder grader, CLI |
| `tasks.py`, `run.py`, `analyze.py`, `ab-ladder/grade.py` | Thin shims for the same entry points |
| `suite.json` | The committed 30-task Phase 0 suite (seed `20261130`, 6 tasks in each of 5 families) |
| `ab-ladder/` | Harder 5-tier ladder, generator, and graders |
| `blinded-ab/` | Blinded A/B protocol, runner, and the confirmatory run reported above |
| `ados_benchmark/exact_stats.py` | Short, dependency-free exact sign-flip test; cross-checks the Monte-Carlo analysis |
| `TIMESTAMPS.md`, `CITATION.cff` | External timestamps and how to verify them; how to cite this repo |
| `docs/SENSITIVITY.md` | What the tiers 3–5 design can detect, written before its results |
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
python ab-ladder/grade.py --self-test          # gold 30/30, junk 0/30
python -m ados_benchmark grade DIR_A DIR_B --names control ados
```

The same commands work as `ados-benchmark …` once the package is installed, or via the shims (`python tasks.py`, `python run.py`, `python ab-ladder/grade.py`).

## Inference efficiency

`ados-benchmark efficiency` (or `python -m ados_benchmark.efficiency`) reads a results JSONL from `ados-benchmark run`, or an unblinded `blinded-ab` run directory, and reports per condition: accuracy, tokens and wall-clock latency per solved task, estimated cost per correct answer, and accuracy per 1k tokens, each with a task-level bootstrap 95% CI. Optional filters (`--conds`, `--seeds`, `--max-tier`) select a subset of records. The tool does not open a sealed blinding schedule.

Token counts are taken from the runner logs (`tok_in`, `tok_out`, `secs`) when present. If a record has no counts, they are estimated with `tiktoken` (`cl100k_base`) when that package is installed, otherwise a 4-characters-per-token heuristic, and the table says so. Actual cost uses a configurable USD-per-1M-token price table (`--prices`); local Ollama is $0. `--hypothetical-prices` adds a clearly labelled hypothetical API-cost column; it is not a bill.

```bash
ados-benchmark efficiency results.jsonl -o efficiency.md
```

No efficiency figures are published yet. The gemini-4-neon confirmatory run (tiers 1–2) did not log token counts or latency, and those values were not estimated. See [results/efficiency.md](results/efficiency.md).

## Authorship

I designed the protocols, tasks, acceptance tests and analysis plan. Much of the code was written with AI coding assistants; I review and test it, and every result here comes from the committed code and logs.

## Licence

MIT License, Copyright (c) 2026 Michał Łacina. See `LICENSE`.

This project is not affiliated with Kaggle or Google. It does not contain PLE task data.
