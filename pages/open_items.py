from datetime import timedelta

import streamlit as st

from core import ui
from core.formatting import count, day
from core.open_items import list_open_items
from core.settings import DEMO_DATE

items = list_open_items()
owner = st.selectbox("Owner", ["Everyone", *sorted({i["owner"] for i in items})])
shown = [i for i in items if owner in ("Everyone", i["owner"])]

week_end = DEMO_DATE + timedelta(days=7)
overdue = [i for i in shown if i["overdue"]]
this_week = [i for i in shown if not i["overdue"] and i["due_date"] <= week_end]
later = [i for i in shown if i["due_date"] > week_end]

person = "" if owner == "Everyone" else f" for {owner}"
if overdue:
    verb = "is" if len(overdue) == 1 else "are"
    answer = f"{count(len(overdue), 'item')} {verb} overdue{person}"
else:
    answer = f"Nothing is overdue{person}"
ui.page_header(
    "Open items",
    answer,
    f"{count(len(shown), 'item')} open in total. {len(this_week)} due by {day(week_end)}.",
)


def show_table(rows: list[dict]) -> None:
    ui.table(
        ["What to do", "Event", "Owner", "Due"],
        [[i["next_step"], i["event"], i["owner"], day(i["due_date"])] for i in rows],
    )


if overdue:
    ui.section("Overdue")
    for position, item in enumerate(overdue):
        if position:
            st.divider()
        ui.work_item(
            f"{item['item']}, {item['event']}",
            f"{item['next_step']}.",
            f"{item['owner']} · was due {day(item['due_date'])}",
        )

ui.section("Due in the next 7 days")
if this_week:
    show_table(this_week)
else:
    ui.empty_state("Nothing is due in the next 7 days.")

ui.section("Later")
if later:
    show_table(later)
else:
    ui.empty_state("Nothing else is open.")
