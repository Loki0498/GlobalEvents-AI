"""Create the 4 fictional PDFs. Run it with: python scripts/make_documents.py"""

import sys
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate

FOLDER = Path(__file__).resolve().parent.parent / "data" / "documents"
NOTE = "Fictional document for the GlobalEvents Ops AI demo"

TITLE = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=20, leading=26, spaceAfter=6)
INTRO = ParagraphStyle(
    "intro", fontName="Helvetica", fontSize=10.5, leading=15, spaceAfter=14,
    textColor=HexColor("#566164"),
)
HEADING = ParagraphStyle(
    "heading", fontName="Helvetica-Bold", fontSize=13, leading=18, spaceBefore=12, spaceAfter=4,
    textColor=HexColor("#0F766E"),
)
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=11, leading=16)

NEW_PAGE = None

DOCUMENTS = {
    "venue_agreement.pdf": (
        "Venue agreement",
        "Garden Hall, Bengaluru. Leadership Summit, 22 Jan 2027.",
        [
            ("Hire period", "The hall is hired from 06:00 to 19:00 on 22 Jan 2027. Vendors can "
             "enter for setup from 08:00 on 19 Jan 2027."),
            ("Capacity", "The main hall seats up to 260 guests. The two workshop rooms seat 60 "
             "guests each."),
            ("Hire fee", "The hire fee is INR 3,20,000. Half was paid when the agreement was "
             "signed. The other half is due by 15 Jan 2027."),
            ("Cancellation", "If the event is cancelled more than 30 days before the date, the "
             "venue refunds 80% of the hire fee. Between 15 and 30 days before, it refunds 50%. "
             "Less than 15 days before, there is no refund."),
            NEW_PAGE,
            ("Electricity", "The hall has one mains supply. The venue does not provide backup "
             "power. The organiser must arrange it with the AV vendor."),
            ("Catering", "Outside caterers are allowed. They must leave the kitchen clean by "
             "18:00."),
            ("Music and noise", "Music and loud sound must stop by 18:30."),
            ("Parking", "The venue has 80 car parking spaces. Four of them are next to the "
             "entrance and kept for disabled guests."),
        ],
    ),
    "av_requirements.pdf": (
        "AV requirements",
        "What every AV vendor must provide for the Leadership Summit, 22 Jan 2027.",
        [
            ("Sound", "The vendor provides speakers for 240 guests, 6 wireless microphones and "
             "2 spare microphones."),
            ("Screens", "The main hall needs 2 screens, each at least 4 metres wide. Each "
             "workshop room needs 1 screen."),
            ("Backup power", "Backup power is a must-have. The vendor must bring a 20 kVA "
             "generator that takes over within 10 seconds and can run for 4 hours. A quotation "
             "without backup power is not eligible."),
            NEW_PAGE,
            ("Setup and testing", "Equipment must be ready by 20 Jan 2027. The vendor runs a full "
             "sound, screen and power test at 07:30 on the event day."),
            ("Technicians", "Two technicians must stay on site from 07:00 until the event "
             "closes."),
            ("Recording", "The vendor records the opening session only. Speakers must agree in "
             "writing before they are recorded."),
        ],
    ),
    "vendor_policy.pdf": (
        "Vendor policy",
        "How the Meridian Leadership Series chooses, approves and pays vendors.",
        [
            ("Number of quotations", "Three written quotations are needed for any purchase above "
             "INR 1,00,000."),
            ("Choosing a vendor", "Check the must-have requirements first. A vendor that misses "
             "one is not eligible, however low its price. Score the other vendors on price, setup "
             "time and rating."),
            ("Approval limits", "The event lead can approve a purchase up to INR 6,00,000. Above "
             "that, the programme director must also approve it."),
            NEW_PAGE,
            ("Advance payment", "The advance payment must not be more than 40% of the price. The "
             "rest is paid within 15 days after the event."),
            ("Conflict of interest", "Anyone with a family or financial link to a vendor must say "
             "so in writing and take no part in the decision."),
            ("Insurance", "Every vendor that works on site must have public liability insurance "
             "of at least INR 25,00,000."),
        ],
    ),
    "safety_plan.pdf": (
        "Event safety plan",
        "Leadership Summit, 22 Jan 2027. Draft, not yet signed.",
        [
            ("Safety lead", "Imran Sheikh is the safety lead. He can stop the event at any time "
             "for a safety reason."),
            ("Evacuation", "The main hall has 4 emergency exits. Everyone leaves by the nearest "
             "exit and meets at the assembly point in the east car park. Do not use the lifts."),
            ("First aid", "Two trained first aiders are on site all day. The first aid room is "
             "next to registration."),
            NEW_PAGE,
            ("Power failure", "This section is not complete. It needs the backup power details "
             "from the chosen AV vendor before the plan can be signed."),
            ("Fire", "Smoke machines, candles and open flames are not allowed. Fire extinguishers "
             "are beside every exit."),
            ("Accessibility", "The main hall has 6 wheelchair spaces. Step-free access is through "
             "the north entrance."),
        ],
    ),
}


def _footer(canvas, document) -> None:
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(HexColor("#566164"))
    canvas.drawString(60, 36, NOTE)
    canvas.drawRightString(A4[0] - 60, 36, f"Page {document.page}")


def make_documents(folder: Path = FOLDER) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, (title, intro, sections) in DOCUMENTS.items():
        story = [Paragraph(title, TITLE), Paragraph(intro, INTRO)]
        number = 0
        for section in sections:
            if section is NEW_PAGE:
                story.append(PageBreak())
                continue
            number += 1
            heading, body = section
            story += [Paragraph(f"{number}. {heading}", HEADING), Paragraph(body, BODY)]
        SimpleDocTemplate(
            str(folder / name), pagesize=A4, title=title, author="Fictional demo",
            leftMargin=60, rightMargin=60, topMargin=60, bottomMargin=60, invariant=1,
        ).build(story, onFirstPage=_footer, onLaterPages=_footer)


if __name__ == "__main__":
    make_documents()
    sys.stdout.write(f"Created {len(DOCUMENTS)} PDFs in {FOLDER}\n")
