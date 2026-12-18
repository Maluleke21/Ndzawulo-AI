# Ndzawulo AI

**Live app on Render** · <https://ndzawulo-personal.onrender.com/> · [Open as a guest without signing in](https://ndzawulo-personal.onrender.com/guest)

[**Try the interactive demo**](https://ndzawulo-personal.onrender.com/demo) · [Watch the 50-second walkthrough](https://ndzawulo-personal.onrender.com/walkthrough.mp4) · [Classic V1](https://ndzawulo-personal.onrender.com/classic) · [Optional Google sync](https://ndzawulo-personal.onrender.com/cloud)

## Guest and cloud storage

The two hosted versions share one guest notebook in the same browser profile. No account is required. Guest entries survive refreshes, but clearing site data, ending a private browsing session or changing devices can make them unavailable. Anyone using the same browser profile can see them. Export JSON for a local copy. Task extraction sends text to the server for processing.

Google sign-in opens a separate cloud notebook. Use **Copy guest notes to cloud** in Settings or Classic to copy entries after confirmation. Matching dates and original text (or manual task titles) are skipped. Local copies remain separate. Reload to see cloud changes made on a different device.

## Recruiter demo

The demo opens without an account. Select **Extract tasks & save** on the sample note, check the owners and deadlines in **Tasks**, then open **Notes** to compare with the original. Try your own fictional text too. The server processes text for extraction. Demo notes stay in a separate notebook in this browser across reloads. Use **Settings → Reset demo** to clear them. Please use sample data only.

The hosted demo uses the V2 interface. This repository contains the original V1 assessment, with local persistence and setup instructions below.

## Video guides

- [V1 desktop demo · 20 seconds](docs/desktop.mp4) — the local assessment project in this repository.
- [V2 personal walkthrough · 50 seconds](docs/walkthrough.mp4) — a separate mobile edition showing onboarding, task review, calendar reminders and navigation with simulated sign-in and sample data. V1 runs locally without an account.

Use Download raw file if GitHub does not show a player.

Turn a meeting, voice transcript or email into an extractive summary and a single list of commitments. Review every proposed task beside its source sentence, correct the owner or date, and track overdue, high-priority and completed work across notes.

## Run in a local terminal

Use Python 3.12. Extract the project and open a terminal in the folder containing app.py.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Open http://127.0.0.1:8000. No API key is required. The server must stay running. The UI depends on the API, so opening index.html directly will not work.

## Walkthrough

1. Choose Team meeting and set the note date to 16 December 2026. Extract and save. Check the summary and two tasks. Lerato should confirm the venue on 17 December and Thabo should send the contract by 18 December.
2. Add Voice note and Launch email from the same sample menu. All three sample texts are in app.js. Six tasks now share one list. The High filter shows Naledi's checkout fix.
3. Check the source, edit a task, tick it and reload. Check Done. Export JSON downloads your notebook, including original text.

## Design decisions

- Python and FastAPI separate analysis from the JavaScript interface. The API schema is at /docs. The UI uses native controls to keep setup small.
- engine.py trains scikit-learn logistic regression on 22 short examples with five binary language features. Rules handle negation, names, urgency and dates. A TF-IDF centroid ranks sentences with a small lead bias. The summary quotes salient sentences. No generative model or remote inference is involved.
- The note date anchors relative deadlines. An unqualified weekday means its next occurrence including that date. Missing details stay blank. Check ambiguous dates and implied owners.
- SQLite stores one versioned notebook. A conditional update rejects stale writes with HTTP 409. This makes conflicts visible without a sync service. The tradeoff is rewriting the notebook on every edit.
- The local Python installation uses a single-user SQLite notebook by default. Choose Use browser storage for local guest mode. The hosted versions above provide optional Google sync. Keep the default loopback binding. Anyone with access to this server or database can read the notes. SQLite and exports are unencrypted. Export is one-way. Do not commit real notes or exports.

## Verification

Use the virtual environment's Python executable from above in place of python where needed.

```sh
python -m unittest -v
python evaluate.py
python -m pip install playwright
python -m playwright install chromium
python browser_test.py
```

The 14 unit and API tests cover sample outputs, dates, missing fields, negation, invalid input, cross-origin writes and stale saves. The optional browser test starts an isolated server and temporary SQLite database. It checks both 390 px and 1280 px layouts, capture, persistence, completion, edits, literal markup, search and removal.

## AI development log

I used ChatGPT Codex to build the prototype, move analysis and storage to Python, generate test cases and run the checks. The initial JavaScript parser extracted “Lerato needs” as a name. Making the optional surname match lazy fixed that prototype. The Python version requires capitalised surname tokens and checks the exact owner in the sample tests.

The first version of the Python pipeline classified 17 of 20 hand-written diagnostic sentences correctly. It missed two indirect requests and treated “Review comments were positive” as a command. Normalising polite requests and approval clauses and excluding descriptive past-tense patterns fixed these cases. The same 20 now pass as regression examples. They are no longer an independent accuracy test.

## Further work

Collect a larger unseen set of anonymised transcripts and score owners, dates and task detection separately. Pronouns, multiple speakers, indirect requests and several deadlines in one sentence still need human review. Add encrypted backups, restore and per-task writes before expanding beyond personal use.
