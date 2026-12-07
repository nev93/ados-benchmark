# Cold offline Baba comparison: Astra and Sol, plain vs. ADOS

**No verified WIN in any of the four arms.** This was one cold attempt per model–prompt combination, not an estimate of the effect of ADOS.

Both GPT-6.2 Astra and GPT-6.2 Sol ran at high reasoning effort, plain and with the same frozen Replay Contract ADOS prompt. All four received the same original screenshot, a normalized starting board, and the same written simulator rules. Local code was allowed; web use, previous routes and prior solver files were excluded by the task. Each received an eight-minute wall-clock budget, with no hints or continuation. An initial interrupted batch was discarded in full before a clean restart.

For the fixed evaluator, text pushes ice and cannot overlap it if the required push is blocked. Movement uses the rules active at the start of the tick; blocked automatic movers reverse and try the other direction on that tick. This is a specified offline model, not a claim that an arbitrary native game build behaves identically. An existing unpublished 342-input reference route hit its first WIN at the final input in the checker; removing the last input did not. Neither reference was given to the solvers.

| Model | Prompt | WIN | Latest independently replayed endpoint |
|---|---|---|---|
| GPT-6.2 Astra | Plain | No | 264 inputs. Restored SHIFT, placed ROCK and IS side by side, and brought PUSH above Baba; no way out verified. |
| GPT-6.2 Astra | ADOS | No | 223 inputs. Restored SHIFT and brought the words into the upper chamber; did not finish the sentence and escape. |
| GPT-6.2 Sol | Plain | No | 153 inputs. Staged all three words; did not find a way to restore SHIFT while retaining access. |
| GPT-6.2 Sol | ADOS | No | 62 inputs. Activated Keke's movement; did not deliver IS past the west-facing belt. |

The table reports latest replayable partial files, **not** speed results or a ranking by move length. Some partials were written during an interval where operator timestamps cannot confirm the exact per-arm cutoff; no arm supplied a full WIN at any recorded point. No path used text–ice overlap to reach these endpoints. The useful next test is to make the local word delivery and a viable return route hold together before using the ice gates, not reward an agent simply for reaching a deeper coordinate.

This differs from the [exploratory Neon case](baba-neon.md), which used a different input interface and yielded a route conditional on a permissive ice interpretation. Neither this test nor that case is a native-game certification. Raw prompts, the board and the candidate move strings are withheld from the public write-up to preserve future cold tests.
