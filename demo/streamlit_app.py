# Live demo, part 2: the web page (Streamlit).
#
# What this file does:
#   shows a text box; when a message is routed, it shows the decision, the
#   chance for each of the 7 queues, and the reason. All the routing is done by
#   demo/router.py, so this page can never disagree with the frozen model.
#
# Run locally:  streamlit run demo/streamlit_app.py   (opens on port 8501)
#
# HOW STREAMLIT WORKS (worth knowing): every click re-runs this whole file from
# top to bottom. That is why it reads like a notebook. The model is NOT reloaded
# on every click: Python imports router.py only once per server, and keeps it.
#
# Messages typed into the page are never saved anywhere.

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import router   # demo/router.py: loads the frozen model, routes one message
from router import QUEUES, HUMAN, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD


# ---------------------------------------------------------------
# 1. Words and examples shown on the page
# ---------------------------------------------------------------
QUEUE_MEANING = {
    "FRAUD": "the fraud desk", "CARDS": "the card team", "CHARGES": "the fees and charges team",
    "TRANSFERS": "the transfers team", "TOPUPS": "the top-ups team", "ACCOUNT": "the account team",
    "CASH": "the cash and ATM team", HUMAN: "a person, who reads it first",
}

# One example for each kind of outcome a visitor should see
EXAMPLES = [
    "someone used my card without my permission",                                   # sent to FRAUD
    "my new card still hasn't arrived",                                             # sent to CARDS
    "I didn't withdraw the amount of cash that is showing up in the app.",          # fraud guard -> person
    "Mera UPI ID suddenly work nahi kar raha. Payments receive bhi nahi ho rahe.",  # Hinglish -> person
    "where do eggs come from",                                                      # off-topic
]


# ---------------------------------------------------------------
# 2. The page: title and input
# ---------------------------------------------------------------
st.set_page_config(page_title="Support Inbox Triage", page_icon="🏦", layout="wide")
st.title("Support Inbox Triage")
st.write("Type a customer support message for a digital bank. The model sends it to one of "
         "7 teams, or hands it to a person when it is not sure or sees a fraud hint.")

# The text box remembers its value in st.session_state["message"], so an
# example button can fill it in.
if "message" not in st.session_state:
    st.session_state["message"] = ""


def use_example(text):
    st.session_state["message"] = text


left, right = st.columns(2, gap="large")

with left:
    message = st.text_area("Customer message", key="message", height=110,
                           placeholder="e.g. my card was stolen yesterday")
    st.button("Route this message", type="primary")
    st.caption("Or try an example:")
    for i, text in enumerate(EXAMPLES):
        st.button(text, key=f"example_{i}", on_click=use_example, args=(text,))


# ---------------------------------------------------------------
# 3. The answer (only once something has been typed or picked)
# ---------------------------------------------------------------
with right:
    if message == "":
        st.info("The decision will appear here.")
    else:
        decision, chances, reason = router.route_with_details(message)

        st.subheader(decision)
        st.write(f"Goes to **{QUEUE_MEANING[decision]}**.")

        # Green box when sent automatically, amber when a person reads it
        if decision == HUMAN:
            st.warning(reason)
        else:
            st.success(reason)

        if chances:
            # Highest chance first, so the eye lands on the top queue
            table = pd.DataFrame({"queue": list(chances), "chance": list(chances.values())})
            table = table.sort_values("chance", ascending=False)
            st.caption("Chance for each queue (they add up to 1)")
            st.bar_chart(table, x="queue", y="chance", horizontal=True, sort="-chance", height=280)


# ---------------------------------------------------------------
# 4. Footer: what model this is
# ---------------------------------------------------------------
st.divider()
st.caption(f"Model: baseline (TF-IDF + logistic regression), frozen at `v1-freeze` · "
           f"cut-off {BASELINE_THRESHOLD:.2f} · fraud guard {BASELINE_FRAUD_GUARD:.2f} · "
           f"messages you type are not stored · "
           f"[code on GitHub](https://github.com/Rishabh-Kothari-tech/support-inbox-triage)")
