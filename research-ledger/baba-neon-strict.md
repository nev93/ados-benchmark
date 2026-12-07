# Baba Is You: strict-rule replay (7 December 2026)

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

This is evidence of a **tool-assisted one-shot solve with ADOS**, not evidence of a causal prompt advantage, statistical significance, or a faster solve than Carbon. A Carbon High comparator under the same rules and tool setup is pending; the private prompt and move string are withheld during that comparison.

SHA-256 fingerprints of the retained inputs and output (raw bytes; output includes `KEYS=` and a trailing LF):

- Starting board: `e4799c9049a17f57579effc3e22b812d79f88cfcfa6971f2fe9a5310762d2edd`
- Task rules: `a75142abe16273558dc80357732e71b8f87dc5965466f26cea77c6098eeced0a`
- Neon output: `bc5664f58d646ec255fd9fb254e67a48a4b6e794fb95f04b8fa90338117c81f6`

These fingerprints identify the retained bytes; they are not a public replay bundle or proof of when the artifacts were frozen.
