import streamlit as st

from core import data, ui
from core.formatting import count, day, money
from core.quotations import (
    PRICE_POINTS, RATING_POINTS, SETUP_POINTS, compare, decision_problems,
)

EVENT_ID = "BLR"

event = next(e for e in data.load("events") if e["event_id"] == EVENT_ID)
quotes = compare(data.for_event("quotations", EVENT_ID), event["event_date"])
best = next((q for q in quotes if q["best_match"]), None)
context = f"AV for {event['name']}, {event['city']} · {day(event['event_date'])}"

if best is None:
    ui.page_header(
        context, "No vendor meets the must-have", "Ask for new quotations with backup power."
    )
    st.stop()

cheapest = min(quotes, key=lambda q: q["price"])
if cheapest["eligible"]:
    summary = "It has the highest score of the vendors with backup power."
else:
    summary = (
        f"{cheapest['vendor']} is {money(best['price'] - cheapest['price'])} cheaper, but it "
        "has no backup power, which is a must-have."
    )
ui.page_header(context, f"{best['vendor']} is the best match at {money(best['price'])}", summary)

for column, quote in zip(st.columns(len(quotes)), quotes):
    with column.container(border=True, height="stretch"):
        st.markdown(f"**{quote['vendor']}**")
        if quote["best_match"]:
            ui.status_badge("Best match")
        else:
            ui.status_badge("Eligible" if quote["eligible"] else "Not eligible")
        st.metric("Price", money(quote["price"]))
        score = f"{quote['score']} of 100" if quote["eligible"] else "Not scored"
        st.markdown(
            f":gray[Score:] {score}  \n"
            f":gray[Backup power:] {'Yes' if quote['backup_power'] else 'No'}  \n"
            f":gray[Ready:] {count(quote['days_early'], 'day')} before  \n"
            f":gray[Rating:] {quote['rating']} of 5  \n"
            f":gray[Payment:] {quote['payment_terms']}"
        )
        st.markdown(f"**Why:** {quote['why']}")

with st.expander("How the score works"):
    st.markdown(
        "Vendors without backup power are not scored. The others get points for price, "
        "for being ready up to 3 days early, and for their rating."
    )
    ui.table(
        ["Vendor", f"Price, of {PRICE_POINTS}", f"Setup, of {SETUP_POINTS}",
         f"Rating, of {RATING_POINTS}", "Total"],
        [
            [q["vendor"], *(f"{points:.1f}" for points in q["points"]), f"{q['score']:.1f}"]
            for q in quotes
            if q["eligible"]
        ],
        numbers=(1, 2, 3, 4),
    )

ui.section("Your decision")
decision = st.session_state.get("vendor_decision")
if decision:
    st.success(
        f"{decision['vendor']} approved by {decision['approver']}.",
        icon=":material/check_circle:",
    )
    st.markdown(f"Reason: {decision['reason']}")
    st.markdown(
        ":gray[Saved for this browser session only. The AV vendor check stays failed until "
        "the contract is signed.]"
    )
    if st.button("Change decision"):
        del st.session_state["vendor_decision"]
        st.rerun()
else:
    with st.form("decision"):
        vendor = st.selectbox(
            "Vendor",
            [q for q in quotes if q["eligible"]],
            index=None,
            placeholder="Choose a vendor",
            format_func=lambda q: f"{q['vendor']}, {money(q['price'])}",
        )
        approver = st.text_input("Your name")
        reason = st.text_area("Reason")
        if st.form_submit_button("Approve vendor", type="primary"):
            problems = decision_problems(vendor, approver, reason)
            if problems:
                st.error(" ".join(problems), icon=":material/error:")
            else:
                st.session_state["vendor_decision"] = {
                    "vendor": vendor["vendor"],
                    "approver": approver.strip(),
                    "reason": reason.strip(),
                }
                st.rerun()
