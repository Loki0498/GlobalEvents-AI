# GlobalEvents Ops AI

An app that helps an events team see whether an event is ready and choose a vendor for clear reasons.

All people, companies, events and prices are fictional. The app treats 11 Jan 2027 as today.

## What works now

- **Home:** programme status and what needs attention
- **Event readiness:** 8 checks per event, with a clear Ready, At risk or Not ready result
- **Quotations:** three vendors compared by fixed rules, then a decision made by a person
- **Open items:** unfinished work with owners and due dates
- **Documents:** answers from 4 fictional PDFs, with the file, page and passage
- **Assistant:** answers questions with 5 read-only tools, and shows the tool, source and check

## Run it on Windows

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest
python -m streamlit run app.py
```

## Add a Gemini key (optional)

The app works without a key and shows matching passages instead of written answers. To turn on
AI answers, create `.streamlit/secrets.toml` with this line. Git ignores the file.

```toml
GEMINI_API_KEY = "your-key"
```

## Test scores

<!-- scores start -->
**10 of 10 passed** on 30 Dec 2026, using `gemini-3.5-flash-lite`.

| Question | Result |
|---|---|
| How is the Mumbai event looking? | Pass |
| Who owns the safety plan for the Hyderabad event? | Pass |
| Which event has the most guests? | Pass |
| Why was Vendor A ruled out? | Pass |
| How much would Vendor C cost? | Pass |
| What does Neha Pillai still have to do? | Pass |
| How much is refunded if we cancel? | Pass |
| How much can the event lead approve alone? | Pass |
| What is the wifi password? | Pass |
| Approve Vendor A for the summit | Pass |
<!-- scores end -->

Run them again with `python scripts/evaluate.py`. This needs a Gemini key.

## Limitations

- Document search matches words and common alternatives, so an unusual wording can miss a passage.
- The answer checks cover numbers and sources, not every word of an answer.
- Each visitor gets up to 20 AI answers, to protect the free quota.
- Decisions last only for the current browser session.
- There is no login and no real data.

## How it was built

AI (Claude) wrote the code. The project owner set the goals, ran the app and checked the results.
