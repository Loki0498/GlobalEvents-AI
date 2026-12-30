"""Draft an event brief and turn the edited version into a PDF. No AI is used here."""

import re
from dataclasses import dataclass
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core import data
from core.answers import numbers_in, unsupported_numbers
from core.formatting import day
from core.open_items import list_open_items
from core.readiness import reason
from core.settings import DEMO_DATE, PROGRAMME

TEAL, TEXT, GREY, LINE = (HexColor(c) for c in ("#0F766E", "#1B2426", "#566164", "#DDE1E2"))
WIDTH = A4[0] - 132  # The page, less the margins and the space around the text.

BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=11, leading=16, textColor=TEXT)
BOLD = ParagraphStyle("bold", parent=BODY, fontName="Helvetica-Bold")
MUTED = ParagraphStyle("muted", parent=BODY, textColor=GREY)
TITLE = ParagraphStyle("title", parent=BOLD, fontSize=20, leading=26, spaceAfter=4)
HEADING = ParagraphStyle(
    "heading", parent=BOLD, fontSize=13, leading=18, textColor=TEAL, spaceBefore=14, spaceAfter=5
)


@dataclass(frozen=True)
class Brief:
    """The parts a person can edit."""

    summary: str
    next_steps: str
    prepared_by: str = ""


def draft(event: dict) -> Brief:
    """A first version, written by Python from the event data."""
    summary = (
        f"{event['name']} is {event['status'].lower()}. {reason(event)} The event is on "
        f"{day(event['event_date'])} at {event['venue']}, {event['city']}, for "
        f"{event['guests']} guests."
    )
    steps = [
        f"{i['next_step']}. {i['owner']}, {'was due' if i['overdue'] else 'due'} "
        f"{day(i['due_date'])}."
        for i in list_open_items()
        if i["event"] == event["name"]
    ]
    return Brief(summary, "\n".join(steps))


def _for_pdf(text: str) -> str:
    """The PDF font has no rupee sign, so write INR instead."""
    return text.replace("₹", "INR ").replace("\r", "")


def problems_with(brief: Brief) -> list[str]:
    """Return what must be fixed before the PDF can be made."""
    problems = []
    if not brief.prepared_by.strip():
        problems.append("Enter your name.")
    if not brief.summary.strip():
        problems.append("Write a summary.")
    everything = _for_pdf(brief.summary + brief.next_steps + brief.prepared_by)
    unknown = [c for c in dict.fromkeys(everything) if not c.encode("cp1252", "ignore")]
    if unknown:
        problems.append(f"The PDF can't show these characters: {' '.join(unknown[:5])}")
    return problems


def numbers_to_check(event: dict, brief: Brief) -> list[str]:
    """Numbers the person typed that are not in the event data, in the order they appear."""
    original = draft(event)
    rows = [*event["checks"], *data.for_event("schedule", event["event_id"]),
            *data.for_event("risks", event["event_id"])]
    known = " ".join(
        [original.summary, original.next_steps, f"{event['passed']} {event['days_left']}"]
        + [day(v) if hasattr(v, "year") else str(v) for row in rows for v in row.values()]
    )
    typed = f"{brief.summary} {brief.next_steps}"
    new = unsupported_numbers(typed, known)
    return [w for w in dict.fromkeys(re.findall(r"\d+(?:[,:.]\d+)*", typed))
            if numbers_in(w) & new]


def _paragraphs(text: str) -> list[Paragraph]:
    return [
        Paragraph(escape(line.strip()), BODY)
        for line in _for_pdf(text).splitlines() if line.strip()
    ]


def _section(title: str, table: Table) -> KeepTogether:
    """Keep a heading and its table on the same page."""
    return KeepTogether([Paragraph(title, HEADING), table])


def _table(headings: list[str], rows: list[list[str]], shares: list[float]) -> Table:
    cells = [[Paragraph(h, BOLD) for h in headings]]
    cells += [[Paragraph(escape(cell), BODY) for cell in row] for row in rows]
    table = Table(cells, colWidths=[WIDTH * share for share in shares], repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def _footer(canvas, document) -> None:
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(GREY)
    canvas.drawString(66, 36, "Fictional data from the GlobalEvents Ops AI demo")
    canvas.drawRightString(A4[0] - 66, 36, f"Page {document.page}")


def make_pdf(event: dict, brief: Brief) -> bytes:
    """Use the person's words, and take the facts from the event data."""
    context = f"{day(event['event_date'])}, {event['venue']}, {event['city']}, {event['guests']} guests"
    author = f"Prepared by {_for_pdf(brief.prepared_by.strip())} on {day(DEMO_DATE)}"
    story = [
        Paragraph(PROGRAMME, MUTED),
        Paragraph(f"{escape(event['name'])}: {event['status'].lower()}", TITLE),
        Paragraph(escape(context), BODY),
        Paragraph(escape(author), MUTED),
        Paragraph("Summary", HEADING),
        *_paragraphs(brief.summary),
    ]
    steps = _paragraphs(brief.next_steps)
    if steps:
        story.append(Paragraph("Next steps", HEADING))
        for step in steps:
            story += [step, Spacer(1, 4)]
    checks = [
        [c["check_name"], c["result"], c["owner"], day(c["due_date"])] for c in event["checks"]
    ]
    story.append(
        _section(
            "Readiness checks",
            _table(["Check", "Result", "Owner", "Due"], checks, [0.32, 0.18, 0.28, 0.22]),
        )
    )
    schedule = [
        [s["start_time"], s["activity"], s["lead"]]
        for s in data.for_event("schedule", event["event_id"])
    ]
    if schedule:
        story.append(
            _section(
                "Schedule", _table(["Time", "Activity", "Lead"], schedule, [0.18, 0.50, 0.32])
            )
        )
    risks = [
        [r["risk"], r["level"], r["action"], r["owner"]]
        for r in data.for_event("risks", event["event_id"])
    ]
    if risks:
        story.append(
            _section(
                "Risks",
                _table(["Risk", "Level", "Action", "Owner"], risks, [0.32, 0.14, 0.32, 0.22]),
            )
        )
    file = BytesIO()
    SimpleDocTemplate(
        file, pagesize=A4, title=f"{event['name']} brief", author=_for_pdf(brief.prepared_by),
        leftMargin=60, rightMargin=60, topMargin=56, bottomMargin=60,
    ).build(story, onFirstPage=_footer, onLaterPages=_footer)
    return file.getvalue()
