"""Read the CSV files and check them before anything uses them."""

import csv
from datetime import date
from pathlib import Path

from core.settings import DATA_FOLDER

COLUMNS = {
    "events": ["event_id", "name", "city", "event_date", "guests", "venue", "event_lead"],
    "checks": ["event_id", "check_name", "done", "due_date", "owner", "next_step"],
    "quotations": [
        "event_id", "vendor", "price", "backup_power", "ready_date", "rating", "payment_terms",
    ],
    "tasks": ["event_id", "title", "owner", "due_date"],
    "schedule": ["event_id", "start_time", "activity", "lead"],
    "risks": ["event_id", "risk", "level", "action", "owner"],
}

DATE_COLUMNS = {"event_date", "due_date", "ready_date"}
WHOLE_NUMBER_COLUMNS = {"guests", "price"}
DECIMAL_COLUMNS = {"rating"}
YES_NO_COLUMNS = {"done", "backup_power"}


class DataProblem(Exception):
    """A data file is missing or wrong. The message is safe to show to a user."""


def _convert(column: str, text: str):
    if text == "":
        raise ValueError("empty value")
    if column in DATE_COLUMNS:
        return date.fromisoformat(text)
    if column in WHOLE_NUMBER_COLUMNS:
        return int(text)
    if column in DECIMAL_COLUMNS:
        return float(text)
    if column in YES_NO_COLUMNS:
        return {"yes": True, "no": False}[text.lower()]
    return text


def load(table: str, folder: Path = DATA_FOLDER) -> list[dict]:
    """Return one table as a list of rows. Each row is a dictionary."""
    path = folder / f"{table}.csv"
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            missing = [c for c in COLUMNS[table] if c not in (reader.fieldnames or [])]
            if missing:
                raise DataProblem(f"{path.name} is missing the column: {', '.join(missing)}.")
            raw_rows = list(reader)
    except FileNotFoundError:
        raise DataProblem(f"The file {path.name} is missing from the data folder.") from None

    rows = []
    for line, raw in enumerate(raw_rows, start=2):
        row = {}
        for column in COLUMNS[table]:
            try:
                row[column] = _convert(column, (raw[column] or "").strip())
            except (ValueError, KeyError):
                raise DataProblem(
                    f"{path.name}, line {line}: the value for {column} is not valid."
                ) from None
        rows.append(row)
    return rows


def for_event(table: str, event_id: str) -> list[dict]:
    return [row for row in load(table) if row["event_id"] == event_id]
