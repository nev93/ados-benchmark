# Results included in this checkout

## Matched-condition run that hit the ceiling

A matched-condition pilot of the Phase 0 suite on Kaggle Community Benchmarks (five conditions: no system prompt, structured CoT, the short discovery baseline, the length-matched control, and ADOS) is documented as scoring **100% in every condition**, so the suite could not separate the prompts. That is why `ab-ladder/` exists.

This checkout does **not** include the per-item result table or the model names from that run. The finding is recorded here as documented by the project (see also the first paragraph of `ab-ladder/README.md`). If you have the original CSV, add it under this folder and cite it from the root README.

## Harder ladder

A blinded A/B evaluation of ADOS vs a length-matched control was run on the 12 `ab-ladder/` tasks in tiers 1–2, with one seed and two conditions (24 outputs), against gemini-4-neon (thinking High, max output 1048576, Search grounding off; one independent call per item). Token counts and latency were not logged. ADOS scored 100% (12/12; task-bootstrap 95% CI 100.0–100.0%); the control scored 100% (12/12; 100.0–100.0%). The primary paired difference (ADOS − control) was 0.0 percentage points (CI +0.0 to +0.0; two-sided sign-flip p = 1.000; 12 ties). This is a ceiling result on these 12 tasks: both conditions solved every item. Tiers 3–5 are in progress; nothing has been graded or unblinded. Protocol, frozen scores, and tables: [`../blinded-ab/results/gemini-neon-high/`](../blinded-ab/results/gemini-neon-high/).

## Inference efficiency

`../ados_benchmark/efficiency.py` aggregates tokens, wall-clock latency, estimated cost, and accuracy per 1k tokens from per-call traces. No efficiency figures are published yet: the gemini-4-neon confirmatory run did not log token counts or latency, and those values were not estimated. See `efficiency.md`.
