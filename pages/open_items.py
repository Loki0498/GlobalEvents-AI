import streamlit as st

from core.formatting import count, day
from core.open_items import list_open_items

items = list_open_items()
overdue = [i for i in items if i["overdue"]]

st.title("Open items")
if overdue:
    st.subheader(f"{count(len(overdue), 'item')} overdue, {len(items)} open in total")
else:
    st.subheader(f"Nothing is overdue. {count(len(items), 'item')} open in total")

owner = st.selectbox("Owner", ["Everyone", *sorted({i["owner"] for i in items})])
shown = [i for i in items if owner in ("Everyone", i["owner"])]

st.dataframe(
    [
        {
            "Status": "Overdue" if i["overdue"] else "Open",
            "Item": i["item"],
            "Event": i["event"],
            "Next step": i["next_step"],
            "Owner": i["owner"],
            "Due": day(i["due_date"]),
        }
        for i in shown
    ],
    hide_index=True,
)
