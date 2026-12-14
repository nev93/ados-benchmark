# Baba Is You: a replayed win and a stock-agent run (7–8 December 2026)

**Gemini 4 Neon High with ADOS reached its first WIN on input 459 in a fresh tool-enabled run with no follow-up prompt.** The Antigravity UI reported 29 minutes of work. This result is for the benchmark defined by its frozen starting board and movement rules, not a claim about replay in the commercial game.

## Replay checkpoints

| Check | Independent replay |
| --- | --- |
| First `KEKE IS MOVE` | Input 94 |
| First `ROCK IS PUSH` | Input 427 |
| First physical rock displacement | Input 447 |
| First `FLAG IS WIN` | Input 450 |
| First `WIN` | Input 459, Baba and the flag both at (15,8) |
| Drop the last input | No WIN |
| Apply newly formed `MOVE` immediately instead of next tick | No WIN for the 459-input route |
| Known positive control | First WIN at input 340 |

The model received the strict rules before the run, could write and run local code, and was instructed not to use the web, previous runs, or other models. The repaired local agent profile was checked with a real shell command before the solve. An earlier session without shell access returned 406 moves that failed replay and is not a matched model comparison. The strict replay uses rule snapshots at the start of each tick for movement and a same-tick MOVE reversal when blocked; the 459-input route did not pass the delayed-reversal or immediate MOVE-activation alternatives tested.

## Stock Carbon High: no submission by cutoff

The stock Carbon run used the same frozen board, task prompt and written rules. I ran Carbon High in Antigravity’s built-in Main Agent with default local permissions and no project customizations or ADOS profile. The shared five-hour model quota was at 100% before launch.

| Event (8 December 2026, UTC) | Observation |
| --- | --- |
| 15:28:23.581 | Started the stock Carbon run. |
| 16:28:23.581 | 60-minute cutoff; no final move sequence was submitted. |
| 16:29:44.798 | Cancelled an active background search for a partial route, 81.217 seconds after the cutoff. The session returned to Idle. |

The final transcript contained no final move sequence and the project had no answer file. I recorded a timeout without a submission, so there was no route to replay.

## Stock Neon High: first WIN on input 556

The later stock Neon High run used the frozen board and movement rules without ADOS. Its submitted route reached first WIN on input **556** in the independent checker; removing the final input did not win. The answer file was written **22m 36s** after launch; the UI displayed **23m**. On input 547 the rock pushed the `WIN` word under `FLAG IS`; the route did not rely on `ROCK IS WEAK`.

Both Neon runs solved the task. Stock submitted sooner in these observations; the ADOS run returned a shorter route. Neither run was asked to optimize route length. The 22m 36s is elapsed to the stock answer file; 23m and 29m are rounded UI work labels, not a controlled latency comparison. One run per setup does not establish a prompt effect. The different-model stock Carbon timeout does not establish one either.

## Earlier Carbon partial, excluded from the stock condition

The first Carbon attempt targeted the same board and rules, but the launch UI showed the custom `ados-local-tools` profile instead of the intended stock agent. I retained the endpoint without classifying the run as either a verified stock control or a verified same-prompt comparison.

Carbon returned a partial rather than claiming a win. Independent replay accepted all 244 inputs but found no WIN. The route staged two words of `ROCK IS PUSH`; the unresolved transition was placing the third while keeping a way out for Baba.

Antigravity displayed 56 minutes of work once the full 135-entry history was loaded. The 29- and 56-minute figures are rounded UI work labels. The 60-minute cutoff on the later stock run is a separate elapsed-time measure. Neither Carbon run has an observed time to WIN.

SHA-256 fingerprints of the retained inputs and routes (raw bytes; the Neon route includes `KEYS=` and a trailing LF):

- Starting board: `e4799c9049a17f57579effc3e22b812d79f88cfcfa6971f2fe9a5310762d2edd`
- Task rules: `a75142abe16273558dc80357732e71b8f87dc5965466f26cea77c6098eeced0a`
- Neon output: `bc5664f58d646ec255fd9fb254e67a48a4b6e794fb95f04b8fa90338117c81f6`
- Earlier Carbon partial (not the stock run): `d3ac049d89b440ff8f166fb665bdb42046b220b46ed7b237a266357336066302` (bare 244 move characters, no prefix or newline)

These fingerprints identify the retained bytes; they are not a public replay bundle or proof of when the artifacts were frozen.
