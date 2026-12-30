"""List all unfinished work: readiness checks that are not done, plus other tasks."""

from datetime import date

from core import data
from core.readiness import PASSED, all_events
from core.settings import DEMO_DATE


def list_open_items(today: date = DEMO_DATE) -> list[dict]:
    """Return open work, earliest due date first."""
    events = all_events(today)
    names = {event["event_id"]: event["name"] for event in events}

    items = [
        {
            "event": event["name"],
            "item": check["check_name"],
            "next_step": check["next_step"],
            "owner": check["owner"],
            "due_date": check["due_date"],
        }
        for event in events
        for check in event["checks"]
        if check["result"] != PASSED
    ]
    for task in data.load("tasks"):
        if task["event_id"] not in names:
            raise data.DataProblem(f"tasks.csv uses an unknown event: {task['event_id']}.")
        items.append(
            {
                "event": names[task["event_id"]],
                "item": task["title"],
                "next_step": task["title"],
                "owner": task["owner"],
                "due_date": task["due_date"],
            }
        )
    for item in items:
        item["overdue"] = item["due_date"] < today
    return sorted(items, key=lambda i: (i["due_date"], i["event"], i["item"]))
