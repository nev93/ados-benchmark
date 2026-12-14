# ados-benchmark

I tested what a model’s puzzle solution depended on. Gemini 4 Neon High with ADOS solved a frozen *Baba Is You* board in 459 moves. The independent checker replayed the same inputs with newly formed `MOVE` rules taking effect immediately instead of on the next turn. The route no longer won. [Read the checkpoints and stock runs](#puzzle-replay). The board and move strings are withheld.

I also built an offline grader so a team can test where a prompt changes which tasks the same model solves. [Try it with two of your own prompts](#compare-your-own-prompts) or [regrade the 24 saved answers](#regrade-the-24-saved-answers).

[For paired score comparisons from completed evaluation runs, see my HELM audit](https://github.com/nev93/leaderboard-significance/blob/main/MODEL-EVAL.md).

## Compare your own prompts

Use Python 3.11+ from the checkout root. Choose two prompt labels and a tier before collecting responses. The grader skips code tasks and does not execute response text.

```sh
python3 -m ados_benchmark.compare_prompts --template --tier 1 --labels direct check > pairs.json
# Fill in pairs.json before running the next command.
python3 -m ados_benchmark.compare_prompts --input pairs.json --tier 1 --labels direct check
```

For each listed task, send the same [task Markdown](ab-ladder/tasks/) (for example
[tier1/task1](ab-ladder/tasks/tier1/task1.md)) to the same model in two fresh sessions.
Change only the system prompt. Keep settings, tools and budget fixed. Ask both to
finish with `ANSWER: <answer>`. Replace each JSON `null` with the full saved response
as a JSON string; preserve task order and hashes. Keep private responses out of Git.

The checker verifies local task hashes and regrades the last answer line. Missing
responses stop the comparison; a response with no answer line scores wrong. It cannot
verify what you actually sent. Keys are public. If both solve everything, use a fresh,
harder block rather than concluding the prompts are equivalent. This is a descriptive
comparison, not a replication of the private ADOS intervention.

<details>
<summary>Check the report format offline (synthetic answers, no model result)</summary>

```sh
python3 -m ados_benchmark.compare_prompts --demo --labels direct check
```

This fixture checks that the report separates tasks solved by only one prompt from tasks both prompts solved or missed. It does not evaluate ADOS or any model.

</details>

## Puzzle replay

In Antigravity, Neon High with ADOS submitted the 459-move route without a follow-up. At move 427 the rock became pushable; at 447 it moved; at 450 the flag became the goal. The checker recorded the first win on move 459. [See the checkpoints and the timing test](research-ledger/baba-neon-strict.md#replay-checkpoints). Stock Neon High also won, on move 556; stock Carbon High submitted no route by its 60-minute cutoff. The board and move strings are withheld.

In a [separate AI Studio run](research-ledger/baba-neon.md#the-saved-ai-studio-run-build-a-solver-then-improve-the-route), Neon High with ADOS built a solver before a follow-up, then found a way to restart a conveyor with the player still outside the room. Its 232-move route won when a word could overlap blocked ice. When the rules required the word to push the ice, the route blocked at move 114.

<a id="verify-the-matched-run"></a>

## Regrade the 24 saved answers

From a clean checkout, run this from the repository root with Python 3.11+:

```sh
python blinded-ab/replay_public_scores.py
```

**Expected:** ADOS 12/12, length-matched control 12/12. The script regrades 24 saved answers and verifies the frozen score hash. No API key, model access, or package installation is required.

The tasks did not distinguish the prompts. This check verifies the archived scores, not a fresh run: the ADOS prompt and full responses are withheld. [Protocol](blinded-ab/PROTOCOL.md) · [Answer records, hashes, and results](blinded-ab/results/gemini-neon-high/).

## Results

The matched experiment used Gemini 4 Neon High with search grounding off, one fresh chat per call, and a length-matched control. Tiers 1–2 cover 12 tasks and 24 outputs in one schedule block. Both arms solved all 12 tasks. A follow-up should use fresh tasks with enough room to distinguish the prompts. The web UI did not expose a sampling seed, and no token counts or latency were logged. [Paired results and frozen scores](blinded-ab/results/gemini-neon-high/).

The earlier [Phase 0 pilot](results/README.md) also hit a ceiling. Its model names and per-item table are not included here. For exploratory puzzle runs, see the [research ledger](research-ledger/) and [earlier Baba case](research-ledger/baba-neon.md).

## What’s in the repo

- [Seeded benchmark and deterministic verifiers](ados_benchmark/), with a committed [30-task Phase 0 suite](suite.json).
- [Five-tier ladder](ab-ladder/) with [public answer keys](ab-ladder/keys/). It is not a hidden test set.
- [Blinded A/B protocol and runner](blinded-ab/), [timestamp notes](TIMESTAMPS.md), and [citation](CITATION.cff).
- [Bundled control prompts](prompts/README.md). The ADOS prompt is not in this repository.

## Next

The [tiers 3–5 block](blinded-ab/results/gemini-neon-high-t345/) has a frozen setup and no published scores. See the [sensitivity analysis](docs/SENSITIVITY.md) and [roadmap](ROADMAP.md) for what counts as a completed run, efficiency report, or release.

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

I designed the protocols, tasks, acceptance tests and analysis plan. I used AI coding assistants to implement them. The repository links the public evidence for each result and identifies what is withheld.

## Licence

MIT License, Copyright (c) 2026 Michał Łacina. See `LICENSE`.

This project is not affiliated with Kaggle or Google. It does not contain PLE task data.
