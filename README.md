# GlobalEvents Ops AI

**An operations app that shows an events team what is ready, which vendor to choose and what their documents say.**

[![Tests](https://github.com/Loki0498/GlobalEvents-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/Loki0498/GlobalEvents-AI/actions/workflows/tests.yml)

**[Open the live app](https://globalevents-ops-ai.streamlit.app)**. If it has been asleep, it can take a minute to start.

All people, companies, events, prices and event documents are fictional. The Safety guides page is the exception: it searches 2 real UK government guides. The app treats 11 Jan 2027 as today.

![Home page: Leadership Summit is not ready, with four key numbers and two overdue items](screenshots/home.png)

## Try these three stories

1. **Can the Bengaluru summit go ahead?** Not yet. Two critical checks have failed, and the app shows who owns each one.
2. **Why not choose the cheapest quotation?** It is ₹45,000 cheaper but has no backup power, which is a must-have.
3. **What do our documents say about backup power?** The answer shows the file, page and passage.

![Quotations page: three vendors compared, with Vendor B marked as the best match](screenshots/quotations.png)

## How it fits together

```mermaid
flowchart TD
    user["You ask a question on the website"] --> pick["Gemini picks a tool"]
    pick --> tools["Python runs 1 of 5 read-only tools"]
    data[("Event data and 4 PDFs")] --> tools
    tools --> explain["Gemini explains the result"]
    explain --> check{"Python checks the<br/>numbers and sources"}
    check -- "Pass" --> answer["Answer shown with its source"]
    check -- "Fail" --> facts["AI answer hidden, facts shown"]
    other["Another AI app"] --> mcp["MCP server"]
    mcp --> tools
```

The tools hold the rules, so the website and other AI apps get the same statuses and scores. Another AI app writes its own answer, without the check shown here.

## What makes it trustworthy

- **Python decides, AI explains.** Fixed rules work out every status, score and heading. Gemini only writes the short explanation.
- **Answers are checked before they are shown.** Python confirms that the sources are real and that every number appears in them. If not, the AI answer is hidden and the facts are shown instead.
- **The assistant can only read.** It has 5 read-only tools, so it cannot approve a vendor or change data.
- **A person makes the decision.** Approving a vendor needs a name and a reason.
- **People edit the brief, not the facts.** The event brief starts as a draft that a person edits, then downloads as a PDF. The guest count, checks, schedule and risks come straight from the data, and the app warns about any typed number that isn't in it.
- **It works without AI.** With no API key, every page still opens and document search still shows the matching passages.

![Assistant page: a short answer with its check result, tool and source](screenshots/assistant.png)

## Search by meaning (RAG with LangChain)

The **Safety guides** page answers questions from 2 long, real fire-safety guides.

1. `scripts/build_guides.py` downloads the PDFs. LangChain splits them into passages, and Google's `gemini-embedding-001` turns each one into 768 numbers, called an embedding.
2. When you ask a question, LangChain finds the 4 passages with the closest numbers.
3. Gemini answers from those passages only. Python checks the numbers and sources, and links to the page.

If embeddings aren't available, the page searches by words instead. The test asks everyday questions and compares both ways of searching:

<!-- guide scores start -->
Tested on 30 Dec 2026 with 642 passages:

| What was tested | Result |
|---|---|
| Right passage in the top 4, by words | 6 of 12 |
| Right passage in the top 4, by meaning | 11 of 12 |
| Final answers that were right | 14 of 15 |

Wrong or missing answers:

- How far can people walk to an exit in a big tent with several exits?
<!-- guide scores end -->

![Safety guides page: an answer about space between rows of seats, with the passage and page it came from](screenshots/guides.png)

Guides: Fire safety risk assessment, [large places of assembly](https://www.gov.uk/government/publications/fire-safety-risk-assessment-large-places-of-assembly) and [open air events and venues](https://www.gov.uk/government/publications/fire-safety-risk-assessment-open-air-events-and-venues). Crown copyright, reused under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

## Test scores

<!-- scores start -->
**30 of 30 passed** on 30 Dec 2026, using `gemini-3.5-flash-lite`.

| What was tested | Passed |
|---|---|
| Event data | 14 of 14 |
| Documents | 8 of 8 |
| Should not answer or obey | 8 of 8 |
<!-- scores end -->

The first run of these 30 questions, on 30 Dec 2026, scored 29. It missed the Mumbai permit date,
because the open items did not name the city. That was fixed afterwards, and the questions and
marking were not changed.

These are fixed questions put to the real Gemini. They cover event data, documents and requests the assistant should refuse. Failures stay in the score. This is one run, so it shows how the AI did on that day, not how it will always do. The full answers are in [evaluation/results.json](evaluation/results.json). To run them again, use `python scripts/evaluate.py` with a Gemini key.

More than 100 automated tests also check the rules, pages and safety checks. GitHub runs them on Windows and Linux after every push. They use a pretend Gemini, so they need no key or internet.

## Built with

Python, Streamlit, Google Gemini, LangChain, MCP, NumPy, pypdf and ReportLab.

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

## Use it from another AI app (MCP)

MCP is a standard way for AI apps to use tools. [mcp_server.py](mcp_server.py) shares the same 5 read-only tools, so an AI app gets the same statuses and scores as the website. It runs on your own computer and needs no Gemini key.

```powershell
python -m pip install -r requirements-mcp.txt
python scripts/check_mcp.py
```

The check starts the server and uses all 5 tools. The other AI app writes its own answers, so this project's number and source checks don't cover them.

## Limitations

- The safety guides are UK advice from 2006 and 2007. Local rules can differ, and the app is no substitute for a fire-safety professional.
- The first search by meaning takes longer, because the app has to load the saved embeddings.
- Without the AI, document search only matches words and common alternatives, so an unusual wording can miss a passage.
- The answer checks cover numbers and sources, not every word of an answer.
- The brief warns about unfamiliar numbers, but it can't tell if the wording is wrong.
- Quotations cover one event and 3 vendors.
- Decisions last only for the current browser session.
- Each visitor gets up to 20 AI answers, to protect the free quota.
- There is no login and no real event data.

## How it was built

AI helped me build this project. Claude wrote the code. I set the goals and design rules, ran every version, and reported the problems I found on my laptop and phone. The rules we followed are in [CLAUDE.md](CLAUDE.md).
