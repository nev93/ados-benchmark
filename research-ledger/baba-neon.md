# A new route is evidence, even when it is not a verified win


## The saved AI Studio run: build a solver, then improve the route

The saved run identifies **Gemini 4 Neon, thinking High, with code execution on**. The saved system instructions match the replay-focused ADOS variant (Replay Contract), rather than the separately archived Curiosity D wording. The original private board was visually cross-checked against the archived board; the share preview is a re-encoded image rather than a byte-identical file.

The archived excerpts show a move builder and a modeled solution **before the supplied continuation**. After the continuation, the model re-read the board and built a different, 232-input route, rather than simply resuming the earlier state. The new route stages the words first, then has Keke restore SHIFT inside the room while Baba stays outside. That removes the earlier dependence on Keke pushing Baba through the exit. The exact final move string in the saved run matches the archived output.

The independent checker reaches WIN at 232 in **all 12 permissive ice variants**, and in **none of the 12 push-first variants**, where the route is first blocked at input 114. The saved run therefore documents solver construction and an improved conditional route, not checkpoint resumption, a one-shot result, a native-game win, or a measured prompt advantage.

## A separate 222-input route and the Carbon observation

In a custom Baba Is You level, an agent needs the conveyor rule off to stage text and on to deliver it. The problem is not just turning a rule back on: the player must also remain outside the room so the next stage is reachable. Neon, given the Bottleneck-first ADOS variant, used Keke as a second actor. While Baba stayed outside, Keke moved a rule word inside the room to restore SHIFT. The transcript supplied 222 primitive inputs from reset, not just a search state marked successful.

The archived **Carbon High** Antigravity parent session recorded no win after approximately 88 minutes of wall time. That session was not a clean control and included other work. The **Neon** trace is a separate exploratory run with no reliably established end-to-end time. It is worth inspecting because it produced a different, executable route through the bottleneck, not because the model labels prove an ADOS effect.

## What happened when the route was replayed independently

| Ice interaction in the external simulator | Outcomes | First consequential result |
|---|---:|---|
| Overlap permitted when a push cannot move the ice | 12 of 12 variants reach WIN | The first win is at input 222 |
| Push-first, no overlap | 0 of 12 variants reach WIN | The ice moves before the next input is blocked at 106 |

The variants sweep other modeled timing choices. They are not independent trials or probabilities. The run does **not** establish a native-game win. The exact board, moves and raw traces are kept out of this public portfolio so they cannot leak into a future clean test. This case reports an independently checked conditional route, not a published native-game certificate.

## What this changes in the experiment

Measure the first externally replayed change that opens a new route, not just the solver's final claim or time spent searching. Count a full solve only when the route ends in a win in the game or in a checker validated against the decisive game interaction. To isolate the effect of ADOS, compare against a different prompt on the **same** model, original input, tool policy and budget, and log failures and ties too. See the [separate matched Neon experiment](../blinded-ab/results/gemini-neon-high/).
