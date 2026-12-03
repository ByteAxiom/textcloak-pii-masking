# TextCloak

TextCloak hides personal information in a prompt before you paste it into an AI
chat. Everything runs on your own computer.

```
Input:   Call Maya Torres at +1 813-555-1234 ext. 45, SSN 123-45-6789
Output:  Call [NAME_1] at [PHONE_NUMBER_1], SSN [SSN_1]
```

It masks names, emails, phone numbers, street addresses (including units and PO
boxes), and SSNs. The same value always gets the same placeholder, so an AI reply
can be turned back into the real values.

There is also an optional clue check. After masking, it looks for details that
can still point to a person: a city or state, a job, an age, family members,
health conditions, or a school. You choose Mask or Keep for each one.

TextCloak helps you review a prompt. It does not guarantee that all sensitive
information is removed.

This project was made for an independent study at USF.

## Setup

Needs Python 3.10 or newer

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python3 -m spacy download en_core_web_lg
```

The clue check uses a local model for jobs. To use it, install
[Ollama](https://ollama.com), then:

```bash
ollama pull llama3.2
```

Notes:

- Windows: if `python3` doesn't work, use `python`. If PowerShell blocks
  `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- WSL: install Ollama inside WSL, not only on Windows. Windows Python cannot
  reach an Ollama that runs only inside WSL. Keep the venv in your Linux home
  (`~/`); a venv under `/mnt/c` is very slow.
- Ubuntu: if making the venv fails, run `sudo apt install python3-venv`

## Run

```bash
streamlit run run_ui.py            # web page at http://localhost:8501
python3 run_cli.py                 # terminal version
python3 run_tests.py               # 42 tests (Ollama not needed)
```

On the web page: paste text and click **Redact**. **Show mask** lists every
placeholder. **Strict** also flags unclear names and turns on the clue check.

In the terminal: pick a mode, type a prompt, or use `/cmd` to see the commands
(`/restore`, `/vars`, `/mode`, `/exit`...).

## What it finds

| Type | How | Examples |
| --- | --- | --- |
| Names | spaCy name model (through Presidio) | `Maya Torres`, `emily rhodes` |
| Emails | Presidio email rule | `maya@example.com` |
| Phones | Strict US rule, plus `+` international numbers | `(813) 555-1234`, `+1 813-555-1234 ext. 45`, `+44 20 7946 0958` |
| Addresses | Street, unit, city, state, ZIP; PO boxes; city-state-ZIP | `310 Bay St #5, Dunedin, FL 34698`, `PO Box 4471` |
| SSNs | Strict rule that rejects impossible numbers (000, 666, 9xx...) | `123-45-6789` |

Placeholders already written in your text, like a literal `[NAME_1]`, are never
reused, so restoring a reply stays correct.

Leftover clues:

| Clue | How |
| --- | --- |
| Location | spaCy place names (cities, states, countries) |
| Occupation | Job title list plus one question to the local model |
| Age | Patterns like `34-year-old`, `I am 34`, `born in 1987` |
| Family | Family words and phrases like `lives alone` |
| Health | Condition and treatment words, and `7 months pregnant` |
| School | School names, `majoring in ...`, `junior at ...` |

A clue is only shown if its exact words appear in the text, so the model cannot
make one up.

## Evaluation

All test data is synthetic: made-up names, numbers, and addresses.

```bash
python3 evaluation/phase1/run_phase1_eval.py      # poster test set
python3 evaluation/evaluate.py --split test       # broader stress test
```

Add `--skip-llm` to `evaluate.py` to skip the Ollama part.

**Poster test set** (`evaluation/phase1/`): 40 prompts with 59 labeled PII
items, and 25 prompts with 55 labeled clues.

| | TextCloak | Stock Presidio |
| --- | --- | --- |
| PII items fully hidden | 100% (59 of 59) | 81% (48 of 59) |
| Addresses fully hidden | 10 of 10 | 0 of 10 |
| Clue recall / precision | 87% / 92% | not available |

**Stress test** (`evaluation/test_set.jsonl`): 55 texts with 13 PII types,
including types TextCloak does not cover yet, hard negatives, and existing
placeholders. It reports precision, recall, and F1 for each type, and compares
the rules, the name model, stock Presidio, and the clue check separately.
TextCloak scores F1 0.72 here (stock Presidio 0.67). Full results are in
`evaluation/results_test.md`.

## Code

```
src/textcloak/
  config.py        PII types, modes, Ollama settings
  detection/       finding PII and making placeholders
  review/          unclear names and the clue check
  cli/             terminal app
  ui/              web page
tests/             42 tests
evaluation/        labeled test sets, scoring scripts, results
```

## Limits

- US formats and English only
- Can miss a lone first name ("Email the report to Jordan.")
- Order or reference numbers shaped like an SSN can be masked by mistake
- Ages written loosely ("in his 60s", "sixty-year-old") are often missed
- Birth dates, passport, license, financial, and medical ID numbers are not
  covered yet
- Clues are flagged for you to decide; they are not masked automatically
- The test sets are small and synthetic
- It helps you review a prompt; you still decide what to send

## Future work

- Birth dates, ID, financial, and medical identifiers
- Telling order and reference numbers apart from SSNs
- Loosely written ages
- A larger evaluation (for example TAB, AI4Privacy, SynthPAI) and a usability
  study

## License

MIT. See `LICENSE`.
