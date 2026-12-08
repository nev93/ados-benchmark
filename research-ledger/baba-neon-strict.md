# Baba Is You: one board, two model runs (7–8 December 2026)

**Gemini 4 Neon High reached the first WIN on input 459 in one tool-enabled attempt.** The Antigravity UI reported 29 minutes of work. This result is for the benchmark defined by its frozen starting board and movement rules, not a claim about replay in the commercial game.

| Check | Independent replay |
| --- | --- |
| First `KEKE IS MOVE` | Input 94 |
| First `ROCK IS PUSH` | Input 427 |
| First physical rock displacement | Input 447 |
| First `FLAG IS WIN` | Input 450 |
| First `WIN` | Input 459, Baba and the flag both at (15,8) |
| Drop the last input | No WIN |
| Known positive control | First WIN at input 340 |

The model received the strict rules before the run, could write and run local code, and was instructed not to use the web, previous runs, or other models. The repaired local agent profile was checked with a real shell command before the solve. An earlier session without shell access returned 406 moves that failed replay and is not a matched model comparison. The strict replay uses rule snapshots at the start of each tick for movement and a same-tick MOVE reversal when blocked; the 459-input route did not pass the delayed-reversal or immediate MOVE-activation alternatives tested.

## Verified endpoints; Carbon attempt excluded from controls

Both submissions targeted the same starting board and written rules. I graded both routes outside the models’ own simulators. The requested Carbon condition was the stock agent with no ADOS. During launch, the assistant selected `ados-local-tools` instead. That was a setup error, not a change to the requested protocol. The UI selection does not establish which instructions Carbon actually received. This run is excluded from the control comparison; the endpoint below is retained as a record of the misconfigured attempt.

| Model | Antigravity “Worked for” | What independent replay established |
| --- | ---: | --- |
| Gemini 4 Neon High | 29 min | First WIN at move 459; move 458 did not win |
| Gemini 4 Carbon High | 56 min | 244 valid moves, no WIN |

Carbon finished on its own and returned a partial, not a claimed win. It had staged two words of `ROCK IS PUSH`. The unresolved transition was placing the third while preserving Baba's way out. That is an observed endpoint, not proof that this route had no continuation.

The 56-minute figure is the UI label after the complete 135-entry conversation log loaded; it also appeared in the desktop UI. Earlier partial loads displayed lower values for the same response. These are rounded UI work labels, not independently measured wall-clock times. Carbon has no observed time to WIN. These two outcomes do not estimate a win rate, establish a model ranking, or isolate an ADOS effect.

SHA-256 fingerprints of the retained inputs and output (raw bytes; output includes `KEYS=` and a trailing LF):

- Starting board: `e4799c9049a17f57579effc3e22b812d79f88cfcfa6971f2fe9a5310762d2edd`
- Task rules: `a75142abe16273558dc80357732e71b8f87dc5965466f26cea77c6098eeced0a`
- Neon output: `bc5664f58d646ec255fd9fb254e67a48a4b6e794fb95f04b8fa90338117c81f6`

- Carbon move sequence: `d3ac049d89b440ff8f166fb665bdb42046b220b46ed7b237a266357336066302` (bare 244 move characters, no prefix or newline)

These fingerprints identify the retained bytes; they are not a public replay bundle or proof of when the artifacts were frozen.
