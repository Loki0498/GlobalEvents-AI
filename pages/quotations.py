import streamlit as st

from core import data
from core.formatting import count, day, money
from core.quotations import compare, decision_problems

EVENT_ID = "BLR"

event = next(e for e in data.load("events") if e["event_id"] == EVENT_ID)
quotes = compare(data.for_event("quotations", EVENT_ID), event["event_date"])
best = next((q for q in quotes if q["best_match"]), None)

st.title("Quotations")
st.caption(f"AV for {event['name']}, {event['city']}, {day(event['event_date'])}")

if best is None:
    st.warning("No vendor meets the must-have requirement. Ask for new quotations.")
    st.stop()

st.subheader(f"{best['vendor']} is the best match at {money(best['price'])}")
cheapest = min(quotes, key=lambda q: q["price"])
if not cheapest["eligible"]:
    saving = money(best["price"] - cheapest["price"])
    st.write(
        f"{cheapest['vendor']} is {saving} cheaper, but it has no backup power, "
        "which is a must-have."
    )

for column, quote in zip(st.columns(len(quotes)), quotes):
    with column.container(border=True):
        st.markdown(f"**{quote['vendor']}**")
        if quote["best_match"]:
            st.write("Best match")
        elif quote["eligible"]:
            st.write("Eligible")
        else:
            st.write("Not eligible")
        st.metric("Price", money(quote["price"]))
        st.write(f"Score: {quote['score']} of 100" if quote["eligible"] else "Score: none")
        st.write(f"Backup power: {'Yes' if quote['backup_power'] else 'No'}")
        st.write(f"Ready {count(quote['days_early'], 'day')} before the event")
        st.write(f"Rating: {quote['rating']} of 5")
        st.write(f"Payment: {quote['payment_terms']}")

with st.expander("How the score works"):
    st.write(
        "A vendor without backup power is not eligible. Other vendors get up to 50 points "
        "for price, 25 for setup time and 25 for rating."
    )

st.header("Your decision")
decision = st.session_state.get("vendor_decision")
if decision:
    st.success(f"{decision['vendor']} approved by {decision['approver']}.")
    st.write(f"Reason: {decision['reason']}")
    st.caption(
        "This is saved for this browser session only. The AV vendor check stays failed "
        "until the contract is signed."
    )
    if st.button("Change decision"):
        del st.session_state["vendor_decision"]
        st.rerun()
else:
    with st.form("decision"):
        eligible = [q for q in quotes if q["eligible"]]
        vendor = st.selectbox(
            "Vendor",
            eligible,
            index=None,
            placeholder="Choose a vendor",
            format_func=lambda q: f"{q['vendor']}, {money(q['price'])}",
        )
        approver = st.text_input("Your name")
        reason = st.text_area("Reason")
        if st.form_submit_button("Approve vendor", type="primary"):
            problems = decision_problems(vendor, approver, reason)
            if problems:
                st.error(" ".join(problems))
            else:
                st.session_state["vendor_decision"] = {
                    "vendor": vendor["vendor"],
                    "approver": approver.strip(),
                    "reason": reason.strip(),
                }
                st.rerun()
