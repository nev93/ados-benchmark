# ADOS research-challenge ledger

**Which tasks become solvable when the prompt changes, and at what cost?** This is an evidence ledger, not a human-vs-model leaderboard. Research sources establish why a task is of interest and how to check it; they do not establish that its authors tried the same model task, or that a model surpassed them.

I log passes, failures, and runs with no submission separately. The strict Baba case study tracks two replayed Neon wins and a stock Carbon run that reached its cutoff without submitting a route. The ladder is where I compare prompts on the same model.

[First 2026 paired reconstruction results](2026-paired-pilot.md): Sol 3/4 plain, 3/4 with ADOS.

## Calibration runs

| Task | Model and setting | Elapsed | Outcome | What the evidence supports |
|---|---|---:|---|---|
| Baba Is You, frozen strict rules | Gemini 4 Neon High + ADOS, Antigravity, local code | 29 min reported by UI | **First WIN at input 459**; input 458 does not win | [Independently replayed one-shot benchmark pass](baba-neon-strict.md). Not a matched prompt comparison. |
| Baba Is You, frozen strict rules | Gemini 4 Neon High, stock, no ADOS | 22m 36s to answer file | **First WIN at input 556**; input 555 does not win | [Independently replayed stock Neon win](baba-neon-strict.md#stock-neon-high-first-win-on-input-556). |
| Baba Is You, frozen strict rules | Gemini 4 Carbon High, stock Main Agent, Antigravity, local code | 60 min cutoff; background task cancelled at 61 min 21 s | No final move sequence by cutoff; nothing to score | [Stock control, same frozen task](baba-neon-strict.md#stock-carbon-high-no-submission-by-cutoff). Cross-model and cross-profile comparison with the Neon win. |
| Baba Is You, frozen strict rules | Gemini 4 Carbon High, earlier custom-profile selection, Antigravity, local code | 56 min reported by fully loaded UI | 244 valid moves; no WIN | [Earlier run, excluded from stock control](baba-neon-strict.md#earlier-carbon-partial-excluded-from-the-stock-condition). |
| Baba Is You, frozen strict rules | Neon High + ADOS, Antigravity, shell unavailable | UI reported 6 s worked | Claimed 406-move WIN; independent replay rejected it | Tool-disabled run; not comparable with the working-shell setup. |
| Baba Is You, terminal diagnostic | Neon High + original local ADOS profile | Not logged | Terminal unavailable; no route submitted | Tool-access diagnostic, not a solve attempt. |
| Baba Is You, mutable rules | Carbon High, Antigravity parent session | 1h 27m 51s wall-clock | No WIN recorded | Historical observation. The turn included work beyond a clean solve; not a matched no-ADOS control. |
| Same Baba challenge, model-transcribed board | Hydrogen High + baseline ADOS, Antigravity | 16m 41s active after resume; 53m 31s wall-clock | Self-replay: WIN at move 249. Screenshot-based check: 0/24 configurations reached WIN. | At move 10 the route enters a cell occupied by a wall in the screenshot-based checker. Not counted as a solve. No native replay recorded. |
| Baba Is You, solver then alternate route | Gemini 4 Neon, AI Studio, Replay Contract ADOS | Not verified | 232 concrete inputs after the supplied continuation; 12/12 permissive wins, 0/12 push-first wins | [Saved run audited and route independently replayed](baba-neon.md#the-saved-ai-studio-run-build-a-solver-then-improve-the-route); not a native-game or matched prompt win. |
| Baba Is You, remote conveyor restoration | Neon + Bottleneck-first ADOS, exploratory | Not verified | 222 concrete inputs; 12/12 permissive variants won, 0/12 push-first variants won | [Independently replayed conditional route](baba-neon.md), not a native-game or matched prompt win. |
| Baba Is You | Neon High + baseline ADOS, proposed Antigravity one-shot | Not launched | Setup blocked | Model selection and prompt-delivery conditions were not available as specified. Not a solver failure. |
| Reasoning ladder tiers 1–2 | Neon High, ADOS vs length-matched control | Not logged | 12/12 vs 12/12 | [Published paired ceiling result](../blinded-ab/results/gemini-neon-high/); not evidence of a gain. |

The Antigravity entries summarize historical logs and source audits, with raw local paths, solver outputs, and private prompts withheld. They are labeled differently from the public ladder artifacts. The historical Baba timings are not comparable solve times. The 29- and 56-minute displays are UI-reported work labels. The later stock Carbon cutoff and cancellation are wall-clock events, not solve times. The separate Neon exploratory route above came from transcript excerpts; it is not the blocked one-shot attempt.

[Cold strict Baba comparison: Astra and Sol, plain vs. ADOS](baba-strict-matched.md): none of four runs produced a verified WIN.

[FrontierMath Erdős cohort](frontiermath-erdos-cohort.md): 68 exact statement IDs with the initial Fable results.

[Proof-or-counterexample routing pilot](direction-gate-pilot.md): plain Sol 0/2, direction gate 0/2; replayable partial checks.

[Astra crossover](astra-crossover.md): plain Astra 0/2, Astra + unchanged ADOS 0/2 on the same claims.

[Single-graph handoff at exponent 7/5](turan75-handoff.md): Astra + P0 1/1; Astra + P0 with construction patch 1/1.

[7/5 with the upper bound derived](turan75-derived-upper.md): both arms 1/1; [uniform comb-power coefficient](comb-power-uniform.md) from combining their ideas.

## Research challenge intake

[2026 shortlist and acceptance tests](2026-shortlist.md)

| Public source | Proposed test | Status |
|---|---|---|
| [Determination of the fifth Busy Beaver value](https://arxiv.org/abs/2509.12337), Sterin and the bbchallenge collaboration | Use a scoped machine-behavior subproblem with an independently checked certificate. Use a fresh variant when possible. Do not score recall of the published BB(5) value as solving the research problem. | Candidate source; no task frozen and no run yet. |

## Entry and promotion rules

1. Freeze the task, admissible inputs, verifier, prompt revision, model/tools, scoring rules, and budget before a scored run. Put answers and reference code out of solver reach. For public originals, call this *solution withheld at run time*, not training-set blindness. Label transformed tasks as derivatives.
2. Log every scheduled attempt, including failures, invalid self-passes, timeouts, and blocked launches. Record elapsed wall time, time to the first externally checked checkpoint if instrumented, and tokens or cost only when measured. Interrupted active time is a separate field.
3. A solve must pass an external checker or a proof review against the frozen problem. An exact replay on the solver's own simulator is not an external check.
4. A **matched ADOS-vs-control win** changes the prompt condition, not the model, tool policy, budget, or task. A model swap is a separate **cross-model comparison** and does not identify a prompt effect. Report both directions and ties; do not drop cases where the control succeeds.
5. Publish a replayable certificate or scoped evidence link before putting a positive result in the verified table. Do not publish private prompts, credentials, or outputs that expose them.

[Machine-readable run records](runs.csv) · [Research source queue](sources.csv)
