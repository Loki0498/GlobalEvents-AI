"""Fixed values used across the app."""

from datetime import date
from pathlib import Path

PROGRAMME = "Meridian Leadership Series 2027"

# The app always treats this as today, so the demo stories never go out of date.
DEMO_DATE = date(2027, 1, 11)

DATA_FOLDER = Path(__file__).resolve().parent.parent / "data"
