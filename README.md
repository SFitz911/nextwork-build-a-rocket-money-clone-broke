# Build a Rocket Money Clone (broke)

> 📚 **NextWork learning project.** This is a practice project I built while working through NextWork's [Build a Rocket Money Clone (broke)](https://nextwork.ai/projects/774de76c-34c1-49fe-a8e4-951b4dd6ee62) guide. It is part of my **Learning** portfolio and is fully separate from my production projects.

**Category:** Learning › Creative & Real-World AI Builds  
**Status:** 🟡 Partially completed

## Overview

A money app is only trustworthy if the import is right (no doubled rent, no lost coffees, refunds netted off) and the AI never sees raw transactions. I built a small local dashboard to test both, using made-up bank data.

## Summary

I built my own local money dashboard (pocketbook) instead of the guide's app and hosted database. It's Flask plus SQLite on 127.0.0.1 with a start/stop/status script. It imports a made-up 91-row bank CSV through a column mapping, keeps identical same-day purchases, ignores a re-import, excludes the rent copy exported by the second account, nets a refund against its category, and flags categories over their monthly budget. The AI check-in sends only an aggregate monthly summary to a local model (qwen2.5:3b on Ollama), and the page shows exactly what was sent. Partial: this is a substitute app, not the guide's; the model is local instead of OpenRouter; and the Plaid sandbox secret mission wasn't done.

The checks behind this are in [`docs/verification.txt`](docs/verification.txt).

## Skills & tools

Python, Flask, SQLite, CSV import, Privacy by design, Local LLMs (Ollama)

## What I built

- `money.py`: the app. Import with a column mapping, rule-based categories, transfer and duplicate handling, monthly budgets, a summary API, and an AI check-in that sends only aggregates.
- `run.sh`: start, stop and status for the local server (bound to 127.0.0.1).
- `make_bank_csv.py` and `data/bank_export.csv`: made-up bank data with the usual traps (rent exported from two accounts, a refund, identical same-day purchases, different column names).
- `tests/e2e.sh`: empty start, import, re-import, budgets, the November summary, stop/restart persistence, and the AI check-in privacy check. `docs/e2e-run.txt` is a full run.
- `tests/ui_check.mjs` and `docs/dashboard.png`: the page in headless Chrome. `docs/ai-checkin.json` shows what the model was sent and what it answered.

## How to run

```bash
python make_bank_csv.py            # made-up data
./run.sh start                     # http://127.0.0.1:5180
python money.py import data/bank_export.csv
./run.sh stop
tests/e2e.sh                       # SKIP_AI=1 to skip the model call
```

## Verification

I ran the verification command on 2026-12-03. The full output is in [`docs/verification.txt`](docs/verification.txt).

```bash
rm -f data/money.db && SKIP_AI=1 PY=/workspace/nextwork-portfolio/.venv/bin/python PORT=5189 bash tests/e2e.sh | tail -1 | grep -q 'E2E OK' && grep -q 'PASS AI saw only' docs/e2e-run.txt && echo MONEY OK
```

## Notes

The import checks pass, but the AI check-in was wrong about the main point. For November it said most money went on shopping, when housing ($1,250) is far bigger than shopping ($325.90). It did get the over-budget amount right ($175.90). Sending aggregates protects privacy, but the answer still has to be checked against the table.

## What isn't done, and why

This isn't the guide's app or its hosted database, there's no sign-in, the AI runs on a local model rather than OpenRouter, and the Plaid sandbox bank (secret mission) wasn't connected.

---

Original project: <https://nextwork.ai/projects/774de76c-34c1-49fe-a8e4-951b4dd6ee62> · Part of my NextWork Learning portfolio ([hub](https://github.com/SFitz911/nextwork-portfolio)).
