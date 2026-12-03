# Phase I poster evaluation

Synthetic prompts written for the poster evaluation. All names, numbers, and
addresses are made up.

| File | Contents |
| --- | --- |
| `pii_prompts.jsonl` | 40 prompts, 59 labeled PII items (names, emails, phones, addresses, SSNs), including 6 prompts with no PII |
| `clue_prompts.jsonl` | 25 prompts, 55 labeled leftover clues (location, occupation, age), including 3 prompts with no clues |
| `run_phase1_eval.py` | Compares TextCloak with stock Presidio, and scores the clue check |

Run from the repo root (Ollama needed for the clue part):

```bash
python3 evaluation/phase1/run_phase1_eval.py
```

Labels are the exact text that must be hidden. Phone labels include country
codes and extensions; address labels include units, city, state, and ZIP.
