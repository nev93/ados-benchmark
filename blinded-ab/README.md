# Blinded A/B runner

`blind_ab.py` + `analysis.py` implement the blinded protocol described in [PROTOCOL.md](PROTOCOL.md) for comparing a system prompt against a length-matched control (and a no-prompt baseline) on the `ab-ladder` tasks. The same protocol is also exposed as `ados-benchmark blinded` from the installable package.

```
python3 blind_ab.py --run runs/my-run init        # pre-register hashes, create the sealed ID->condition schedule (chmod 000)
python3 blind_ab.py --run runs/my-run solve       # model sees system prompt + task text only; answer keys are chmod 000 meanwhile
python3 blind_ab.py --run runs/my-run anonymise   # grader input = opaque id + task id + extracted ANSWER line
python3 blind_ab.py --run runs/my-run grade       # deterministic grading; never opens the sealed schedule
python3 blind_ab.py --run runs/my-run freeze      # sha256 of scores.json -> audit.log (+ OpenTimestamps stamp if `ots` is installed)
python3 blind_ab.py --run runs/my-run unblind     # verifies the hash, joins with the schedule, runs analysis.py
```

Needs `numpy`, `requests`, a model backend configured for the run, and your own copy of the "ADOS" system prompt at `../prompts/ados.txt` (not included in this repository; any other system prompt file placed there works the same way). The checked-in solver can talk to a local HTTP backend. The published confirmatory run was executed against gemini-4-neon (thinking High, max output 1048576, Search grounding off).

## Confirmatory run (gemini-4-neon)

The run in [results/gemini-neon-high/](results/gemini-neon-high/) compared ADOS to the length-matched control on **12 tasks (tiers 1–2 only), two conditions, one seed** (24 outputs). Model: **gemini-4-neon**, thinking High, max output 1048576, Search grounding off; one independent call per item. Token counts and latency were not logged. Tiers 3–5 are in progress (pre-registered 3 Dec 2026); nothing has been graded or unblinded.

| condition | correct | accuracy | 95% CI (task bootstrap) |
|---|---|---|---|
| ADOS | 12/12 | 100.0% | 100.0–100.0% |
| control | 12/12 | 100.0% | 100.0–100.0% |

Primary contrast (ADOS − control): **0.0 percentage points** (task-bootstrap 95% CI +0.0 to +0.0; two-sided sign-flip permutation test, 200k draws, p = 1.000; 0 tasks ADOS better / 0 control better / 12 ties). **This is a ceiling result** on these 12 tasks: both conditions solved every item, so they did not differ and the ladder's easier tiers did not separate the prompts on this model. No output lacked an ANSWER line. Tokens and truncation rates are not available.

A fresh schedule was sealed before any of these calls. The scores file was hashed and logged (`scores.frozen.sha256` = `090708b6e085323b6dd5f72d6a227179cd64a4325b7b51d9c1faee5766c964c4`) at 2026-12-03 06:13:18 Europe/Warsaw (UTC+1), before the sealed schedule was opened. An OpenTimestamps stamp was requested (pending Bitcoin confirmation). Raw model traces, the per-call prompt packages (which hold the system prompts), and redacted full-text files are **not** published. Grader-visible `anon/` records are included.

## Honest limits of the design (also in PROTOCOL.md)

* The blinding is of **grading and analysis**: the grader sees only opaque IDs and the final answer line; the condition labels are in a sealed file whose hash is logged before any model call; the scores file is hashed and logged before the labels are joined. The person running the experiment is not blind to which system prompts exist. A deterministic grader cannot be influenced by condition-revealing text; `analysis.py` also reports a naive-Bayes "can the condition be told apart from redacted reasoning text?" audit. On this run that classifier was at 7.5% (Wilson 95% 2–26%; chance 50%): no clear text-based identifiability above chance.
* `chmod 000` on the sealed schedule and on the answer-key directory only guards against accidents; a same-user process can still change the mode. The model itself has no tools, so it cannot read either.
* This is 12 tasks and one seed, on one model, and both conditions hit a 100% ceiling. It is not evidence about the unscored tiers of the ladder, and it is not evidence that the prompts are equivalent beyond these 12 tasks.
