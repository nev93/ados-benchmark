# Timestamps

What each OpenTimestamps (`.ots`) proof shows, stated without overclaiming. Verify any proof with the OpenTimestamps client: `pip install opentimestamps-client`, then `ots verify FILE.ots` (needs a Bitcoin node) or `ots info FILE.ots` plus a block explorer.

## Tiers 1–2 confirmatory run (`blinded-ab/results/gemini-neon-high/`)

- `scores.frozen.sha256.ots` commits to the frozen score file (SHA-256 `090708b6e085323b6dd5f72d6a227179cd64a4325b7b51d9c1faee5766c964c4`).
- Upgraded on 3 Dec 2026; it is anchored in **Bitcoin block 978581** (block time 3 Dec 2026, 05:22:35 UTC; merkle root `ffc834e7…781df`, checked against a public block explorer).
- What it proves: the frozen scores existed, unchanged, no later than that block.
- What it does not prove: the order of freeze and unblinding. The local log records the freeze at 05:13:18 UTC and unblinding one second later. The block came about nine minutes later, so that order rests on the log, not on the proof.

## Tiers 3–5 pre-registration (`blinded-ab/results/gemini-neon-high-t345/`)

- `audit.prereg.log.ots` and `config.used.json.ots` were requested on **3 Dec 2026 at 17:43 UTC**. They are pending until Bitcoin confirms them, and will be upgraded in a later commit.
- `audit.prereg.log` is a frozen copy of the audit log as stamped (SHA-256 `d368ac1da01866d3e137da623b942a0569f38ea8e314af3168f47fac73312f34`). `audit.log` keeps growing as the run proceeds, so verify against the copy.
- The audit log holds the pre-registration hashes (protocol, config, task manifest, control prompt, sealed schedule), logged at 15:17 UTC. These files were first pushed to GitHub in commit `effa7c5`, committed at 16:57 UTC on the same day.
- Stamped late: by the time of the stamp, some tier 3–5 responses had already been collected by hand. None had been graded, and the schedule had not been unsealed. So the proof shows that the registered plan existed before any tier 3–5 score or unblinding. It does not show that it existed before the first model call.
- `blinded-ab/PROTOCOL.md` is not edited after registration, because its SHA-256 is in the audit log. Its line "Tiers 3–5 have not yet been run" therefore stays as written at registration.
