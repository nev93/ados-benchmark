# Protocol: blinded A/B test of a reasoning system prompt vs a length-matched control

Written and hashed BEFORE any scored model call (the hash is in the run's audit.log). The SHA-256 logged for a given run is of the protocol file as it stood at that run's pre-registration.

## Question
Does adding the ADOS v1.0 system prompt change accuracy on the auto-graded "ab-ladder" tasks, compared with a length-matched control system prompt? Two-sided; no direction is assumed.

## Materials (frozen before the run)
* **Model:** recorded per run in `config.used.json` and in the run's audit log. The published confirmatory run used gemini-4-neon via the AI Studio web UI (thinking High, max output 1048576, Search grounding off, a fresh chat for each call). Token counts and latency were not logged for that interface.
* **Conditions:** `ados` (ADOS v1.0 system prompt, 6.6 KB) and `control` (neutral structured-reasoning protocol, 6.6 KB, written earlier to match ADOS in length and "procedural look" while prescribing no ADOS notation). A no-prompt `base` condition is supported by the runner but is not part of the confirmatory analysis.
* **Tasks:** the 30 tasks in `ab-ladder/tasks` (5 tiers x 6; seeded generators; answer keys verified by two independent computations; deterministic grader). Task file hashes are in `task_manifest.json`. One wording change was made to the 5 bug-fix tasks before any scoring (see README); answer keys did not change. The confirmatory analysis uses **tiers 1–2 only (12 tasks)**. Tiers 3–5 have not yet been run.
* **Identical for every condition:** user message (a fixed one-paragraph wrapper + the task text), one attempt per (task, seed), no tools, same seeds. Sampling settings, context window and output cap are whatever the chosen interface applies; they are recorded in the run config.
* **Seeds:** confirmatory analysis uses seed 1 only.

## Blinding mechanism
1. `init` creates the schedule of all calls with a random opaque ID per call and writes the ID -> (condition, task, seed) map to `schedule.sealed.json`, hashes it into the audit log, and makes it unreadable (chmod 000) until the unblind stage.
2. The solver (the model) receives only the system prompt of its condition and the task text. The answer-key directory is chmod 000 while solving; the model has no tools.
3. Raw outputs are stored by opaque ID and contain no condition label.
4. `anonymise` creates (a) grader-visible records: opaque ID, task ID and the extracted `ANSWER:` line only; (b) a redacted full-text copy (terms distinctive of either system prompt removed) used only for a post-hoc blinding audit.
5. `grade` scores the anonymised records deterministically against the private keys and never opens the sealed schedule.
6. `freeze` writes scores.json read-only and records its SHA-256 in the audit log (and requests an OpenTimestamps stamp) BEFORE unblinding.
7. `unblind` verifies the hash, opens the schedule, and runs the pre-specified analysis.

Limits of the blinding, stated in advance: the person running the experiment knew which prompts existed and set up the schedule; the claim is about grading and analysis being blind to condition and about scores being frozen before the join. A deterministic grader cannot be unblinded by text; whether free text would have revealed the condition to a human/LLM judge is measured in the blinding audit.

## Primary analysis (confirmatory)
* Outcome per output: correct (1) / incorrect (0). A truncated output or an output without an `ANSWER:` line is incorrect. No re-tries or manual rescoring.
* Unit of analysis: the task. For each condition, task-level accuracy = mean over seeds. Primary contrast: ADOS minus control, mean of the 12 paired task-level differences.
* Uncertainty: 95% percentile bootstrap over tasks (20,000 resamples); two-sided sign-flip permutation test on the paired differences (200,000 draws); alpha = 0.05.
* The confirmatory set is 12 tasks × 2 conditions × 1 seed (24 outputs). Only a complete seed block (all 12 tasks × 2 conditions) enters the analysis. If both conditions score 100%, the result is reported as a ceiling on this task set — not as evidence that the prompts are equivalent on harder tasks.

## Secondary / exploratory (no multiplicity correction)
Accuracy by tier; mean output tokens and truncation rate when those are logged; tasks solved at least once; blinding audit (can ADOS vs control be told apart from redacted text? naive-Bayes, 5-fold CV x5). Contrasts that include a `base` condition are reported only when that condition is run.

## What is not claimed
No claim about other models, other task types, or real-world performance; no claim from tiers or contrasts not listed above. If the primary contrast is not significant, the result is reported as "no detectable difference at this sample size" — not as equivalence. A ceiling on tiers 1–2 is not a result about tiers 3–5.
