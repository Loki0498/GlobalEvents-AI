"""Start the app: set up navigation, then run the chosen page safely."""

import logging

import streamlit as st

from core import ui
from core.data import DataProblem
from core.formatting import day
from core.settings import DEMO_DATE

st.set_page_config(page_title="GlobalEvents Ops AI", layout="wide")
ui.apply_style()

page = st.navigation(
    {"GlobalEvents Ops AI": [
        st.Page("views/home.py", title="Home", default=True),
        st.Page("views/event_readiness.py", title="Event readiness"),
        st.Page("views/quotations.py", title="Quotations"),
        st.Page("views/documents.py", title="Documents"),
        st.Page("views/guides.py", title="Safety guides"),
        st.Page("views/assistant.py", title="Assistant"),
        st.Page("views/open_items.py", title="Open items"),
        st.Page("views/event_brief.py", title="Event brief"),
        st.Page("views/how_it_works.py", title="How it works"),
    ]}
)

with st.sidebar:
    st.markdown(f":gray[Demo date: {day(DEMO_DATE)}]")
    st.markdown(
        ":gray[All people, companies, events, prices and event documents are fictional. Only "
        "the Safety guides page uses real documents.]"
    )

try:
    page.run()
except DataProblem as problem:
    st.error(f"This page can't load its data. {problem}")
except Exception:
    logging.exception("A page failed")
    st.error("Something went wrong on this page. Refresh the browser to try again.")
