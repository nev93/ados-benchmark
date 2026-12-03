# Prompts

| File | Role | Size |
|---|---|---|
| *(none)* | `base` — no system prompt | — |
| `cot.txt` | Structured chain-of-thought baseline | 807 bytes |
| `discovery.txt` | Short “discovery, not merely optimization” baseline | 910 bytes |
| `control.txt` | Neutral structured-reasoning protocol, written to be length-matched to ADOS v1.0 | 6,561 bytes |
| `ados.txt` | **Not included** in this checkout | 6,624 bytes when present |

To run the ADOS condition, place a UTF-8 copy of ADOS v1.0 at `prompts/ados.txt`. `run.py` and `build_kaggle.py` skip or refuse that condition if the file is missing. Do not commit the file until you are ready to publish it.
