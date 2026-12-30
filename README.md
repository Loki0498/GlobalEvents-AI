# GlobalEvents Ops AI

**An operations app that shows an events team what is ready, which vendor to choose and what their documents say.**

**[Open the live app](https://globalevents-ops-ai.streamlit.app)**. If it has been asleep, it can take a minute to start.

All people, companies, events, prices and documents are fictional. The app treats 11 Jan 2027 as today.

![Home page: Leadership Summit is not ready, with four key numbers and two overdue items](screenshots/home.png)

## Try these three stories

1. **Can the Bengaluru summit go ahead?** Not yet. Two critical checks have failed, and the app shows who owns each one.
2. **Why not choose the cheapest quotation?** It is ₹45,000 cheaper but has no backup power, which is a must-have.
3. **What do our documents say about backup power?** The answer shows the file, page and passage.

![Quotations page: three vendors compared, with Vendor B marked as the best match](screenshots/quotations.png)

## What makes it trustworthy

- **Python decides, AI explains.** Fixed rules work out every status, score and heading. Gemini only writes the short explanation.
- **Answers are checked before they are shown.** Python confirms that the sources are real and that every number appears in them. If not, the AI answer is hidden and the facts are shown instead.
- **The assistant can only read.** It has 5 read-only tools, so it cannot approve a vendor or change data.
- **A person makes the decision.** Approving a vendor needs a name and a reason.
- **People edit the brief, not the facts.** The event brief starts as a draft that a person edits, then downloads as a PDF. The guest count, checks, schedule and risks come straight from the data, and the app warns about any typed number that isn't in it.
- **It works without AI.** With no API key, every page still opens and document search still shows the matching passages.

![Assistant page: a short answer with its check result, tool and source](screenshots/assistant.png)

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

These are 10 fixed questions asked to the real Gemini, so they show how it did on that day, not how it will always do. The full answers are in [evaluation/results.json](evaluation/results.json). To run them again, use `python scripts/evaluate.py` with a Gemini key.

More than 100 automated tests also check the rules, pages and safety checks. They use a pretend Gemini, so they need no key or internet.

## Built with

Python, Streamlit, Google Gemini, NumPy, pypdf and ReportLab.

## Run it on Windows

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest
python -m streamlit run app.py
```

To turn on AI answers, create `.streamlit/secrets.toml` with this line. Git ignores the file.

```toml
GEMINI_API_KEY = "your-key"
```

## Limitations

- Document search matches words and common alternatives, so an unusual wording can miss a passage.
- The answer checks cover numbers and sources, not every word of an answer.
- The brief warns about unfamiliar numbers, but it can't tell if the wording is wrong.
- Quotations cover one event and 3 vendors.
- Decisions last only for the current browser session.
- Each visitor gets up to 20 AI answers, to protect the free quota.
- There is no login and no real data.

## How it was built

AI helped me build this project. Claude wrote the code. I set the goals and design rules, ran every version, and reported the problems I found on my laptop and phone. The rules we followed are in [CLAUDE.md](CLAUDE.md).
