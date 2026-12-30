# GlobalEvents Ops AI

An app that helps an events team see whether an event is ready and choose a vendor for clear reasons.

All people, companies, events and prices are fictional. The app treats 11 Jan 2027 as today.

## What works now

- **Home:** programme status and what needs attention
- **Event readiness:** 8 checks per event, with a clear Ready, At risk or Not ready result
- **Quotations:** three vendors compared by fixed rules, then a decision made by a person
- **Open items:** unfinished work with owners and due dates
- **Documents:** answers from 4 fictional PDFs, with the file, page and passage

The AI assistant is not built yet.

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

## Limitations

- Document search matches words and common alternatives, so an unusual wording can miss a passage.
- The answer check covers numbers and sources, not every word of an answer.
- Decisions last only for the current browser session.
- There is no login and no real data.

## How it was built

AI (Claude) wrote the code. The project owner set the goals, ran the app and checked the results.
