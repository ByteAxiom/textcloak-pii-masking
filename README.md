# TextCloak

TextCloak hides personal information in a prompt before you paste it into an AI
chat. Everything runs on your own computer.

```
Input:   Call Maya Torres at 813-555-1234, SSN 123-45-6789
Output:  Call [NAME_1] at [PHONE_NUMBER_1], SSN [SSN_1]
```

It masks names, emails, US phone numbers, US street addresses, and SSNs. The same
value always gets the same placeholder, so an AI reply can be turned back into the
real values.

There is also an optional clue check. After masking, a local model (Ollama) looks
for details that can still point to a person: a city or state, a job, or an age.
You choose Mask or Keep for each one.

This is a first working version made for an independent study at USF.

## Setup

Needs Python 3.10 or newer

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python3 -m spacy download en_core_web_lg
```

The clue check is optional. To use it, install [Ollama](https://ollama.com), then:

```bash
ollama pull llama3.2
```

Notes:

- Windows: if `python3` doesn't work, use `python`. If PowerShell blocks
  `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- WSL: install Ollama inside WSL, not only on Windows. Keep the venv in your
  Linux home (`~/`), a venv under `/mnt/c` is very slow.
- Ubuntu: if making the venv fails, run `sudo apt install python3-venv`

## Run

```bash
streamlit run run_ui.py            # web page at http://localhost:8501
python3 run_cli.py                 # terminal version
python3 run_tests.py               # tests (Ollama not needed)
```

On the web page: paste text and click **Redact**. **Show mask** lists every
placeholder. **Strict** also flags unclear names and turns on the clue check.

In the terminal: pick a mode, type a prompt, or use `/cmd` to see the commands
(`/restore`, `/vars`, `/mode`, `/exit`...).

## Code

```
src/textcloak/
  config.py        PII types, modes, Ollama settings
  detection/       finding PII and making placeholders
  review/          unclear names and the clue check
  cli/             terminal app
  ui/              web page
tests/
```

## Limits

- US formats and English only
- Can miss a lone first name ("Email the report to Jordan.")
- Addresses need a house number and a street type (St, Ave, Rd...)
- The clue check only looks at cities and states, jobs, and ages. It can miss
  uncommon jobs and ages written loosely ("in her 70s")
- It helps you review a prompt; you still decide what to send
