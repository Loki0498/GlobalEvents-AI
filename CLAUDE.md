# GlobalEvents Ops AI: project rules

A portfolio app that helps an events team answer three questions: is the event ready, which vendor should we choose, and what do our documents say?

All people, companies, events, prices and event documents are fictional. The app must say so. Only the Safety guides page uses real documents.

## Working rules

1. Claude writes the code. The owner is a beginner on Windows 11 with Python 3.14, runs it, and reports what they see.
2. Work one block at a time. Stop after each block until the owner says "next".
3. After each block: run pytest, say what to click, ask one question, commit, run `python scripts/fresh_check.py`.
4. Python calculates every number and status. The AI only explains them. It never decides, approves or changes anything.
5. Never put an API key in the code, a commit or a chat. Keep it in `.streamlit/secrets.toml`, which Git ignores.
6. The app must open and explain itself with no API key.
7. Tests use a fake Gemini. They need no key and no internet.
8. Never show a raw error to the user.
9. Never invent a test score, a result or a source.
10. Pin every package, and add it only when it is first used.

## Demo date

The app treats today as **11 Jan 2027** and shows this on screen, so the stories never go out of date.

## The programme

**Meridian Leadership Series 2027**

| Event | City | Date | Guests | Expected status |
|---|---|---|---|---|
| Leadership Summit | Bengaluru | 22 Jan 2027 | 240 | Not ready |
| Partner Forum | Mumbai | 12 Feb 2027 | 120 | At risk |
| Founders Evening | Hyderabad | 5 Mar 2027 | 80 | On track |

## Readiness rules

Each event has 8 checks: venue contract, AV vendor, catering, safety plan, permits, budget, staffing and guest list.

Each check is **Passed**, **Due** or **Failed**. A check is Failed when it is not done and its due date is before the demo date. It is Due when it is not done and its due date is today or later.

The first matching rule decides the event status:

1. **Not ready**: any critical check has Failed. Critical checks are venue contract, AV vendor, safety plan and permits.
2. **At risk**: any other check has Failed, or any check is Due within 7 days.
3. **Ready**: every check has Passed.
4. **On track**: work is still open, but nothing has failed and nothing is due within 7 days.

## Quotation rules

1. A vendor that misses any must-have requirement is not eligible, however cheap it is.
2. Eligible vendors are scored out of 100:
   - Price, 50 points: lowest eligible price ÷ vendor price × 50
   - Setup time, 25 points: days ready before the event, up to 3, ÷ 3 × 25
   - Rating, 25 points: rating ÷ 5 × 25
3. The highest score is marked "Best match". A person makes the decision and must give a reason.

AV quotations for the Leadership Summit. Backup power is a must-have:

| Vendor | Price | Backup power | Ready | Rating | Score |
|---|---|---|---|---|---|
| Vendor A | ₹4,90,000 | No | 19 Jan 2027 | 4.5 | Not eligible |
| Vendor B | ₹5,35,000 | Yes | 19 Jan 2027 | 4.4 | 97.0, best match |
| Vendor C | ₹6,10,000 | Yes | 19 Jan 2027 | 4.7 | 92.4 |

## The 3 demo stories

1. **"Can the Bengaluru summit go ahead?"** Not yet. The AV vendor and safety plan checks have failed. The page shows who owns each one and the next step.
2. **"Why not choose the cheapest quotation?"** Vendor A is ₹45,000 cheaper than Vendor B but has no backup power, which is a must-have. Vendor B is the best match.
3. **"What do our documents say about backup power?"** The answer shows the file, page and passage. A question the documents don't cover gets "Not found in the documents", not a guess.

## Documents

Four fictional PDFs, made with reportlab: venue agreement, AV requirements, vendor policy and event safety plan.

Every answer must show its source. If no passage answers the question, the app says so. With no API key, it still shows the matching passages.

Python first finds passages by matching words, with no AI. If none match, Gemini may look through every passage. Gemini writes the answer. Python then checks that every source is real and every number appears in the sources. If a check fails, the answer is not shown.

Each visitor gets up to 20 AI answers, to protect the free quota.

## Safety guides

Two real UK government fire-safety guides, reused under the Open Government Licence v3.0. The page must credit them and say that local rules can differ.

`scripts/build_guides.py` downloads, splits and embeds them once, using LangChain. `data/guides/` keeps the passages and embeddings, not the PDFs. The app embeds only the question, finds the 4 closest passages and uses the same checks as the event documents. Without a key, or if embeddings fail, it searches by words.

`scripts/evaluate_guides.py` compares search by words with search by meaning, and checks the final answers. The 4 fictional event documents keep the simpler word search, because 26 passages don't need embeddings.

## The 5 assistant tools

All are read-only:

1. `get_programme_summary`: events, dates and statuses
2. `get_event_readiness`: checks and status for one event
3. `compare_quotations`: eligibility, scores and reasons
4. `search_documents`: matching passages with file and page
5. `list_open_items`: open work, owners and due dates

The AI chooses a tool and Python checks the choice, then runs it. Python also writes the headline, so the main answer is right even if the AI is wrong. The 4 example questions work with no API key.

Each answer shows the tool used, its sources and a check result. The check confirms that every number in the answer appears in the tool's result.

## Test questions

`python scripts/evaluate.py` asks the real assistant 30 fixed questions. A question passes only if the tool, the facts and the source are all right. The script saves every result, including failures, in `evaluation/results.json` and copies the score to the README. Never edit a score by hand. Don't tune the app to one question: fix the general cause.

## MCP server

`mcp_server.py` shares the same 5 tools with other AI apps, on the owner's computer only. It calls `core/tools.py`, so the website and MCP always agree. Every tool stays read-only. Unknown events and owners get a clear message, not a guess. Its package is in `requirements-mcp.txt`, so the website doesn't depend on it.

## Event brief

Python writes the first draft. A person can edit the summary and next steps, and must add their name. The guest count, checks, schedule and risks in the PDF come from the data and can't be edited. The app warns about any typed number that is not in the event data. No AI is used.

## Folders

```text
app.py               starts the app and the navigation
mcp_server.py        shares the 5 tools with other AI apps
views/               one file per page (Streamlit treats a folder named "pages" differently)
core/                rules, data loading, search, assistant, ui.py
data/                CSV files and the 4 PDFs
tests/               pytest tests
scripts/             fresh_check.py, check_mcp.py, build_guides.py, both evaluations and the PDF maker
screenshots/         images for the README
evaluation/          real scores from the test questions
.streamlit/          config.toml (shared), secrets.toml (private)
```

`fresh_check.py` copies the committed code to a temporary folder, installs the packages, runs the tests, confirms the app starts, and checks the MCP server.

## Known limitations

- Decisions and edits last only for the current browser session.
- There is no login, and no real vendor or guest data.
- The assistant and MCP search only the four event documents, not the safety guides. Without the AI, it only matches words and common alternatives.
- The answer check covers numbers and sources, not every word of an answer.

## Not in scope

A public MCP server, user accounts, sending email, and file uploads.
