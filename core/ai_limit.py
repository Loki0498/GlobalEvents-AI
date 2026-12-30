"""Limit AI answers for each visitor, so one person can't use up the free quota."""

import streamlit as st

from core import ai

MOST_AI_ANSWERS = 20


def ai_allowed() -> bool:
    used = st.session_state.get("ai_answers_used", 0)
    return bool(ai.api_key()) and used < MOST_AI_ANSWERS


def count_ai_answer() -> None:
    st.session_state["ai_answers_used"] = st.session_state.get("ai_answers_used", 0) + 1
