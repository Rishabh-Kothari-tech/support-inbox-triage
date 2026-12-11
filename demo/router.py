# Live demo, part 1: the routing logic (no web page here).
#
# What this file does:
#   1. loads the SAVED baseline model (no training), refusing to start if the
#      scikit-learn version does not match the one that saved it
#   2. routes one message with exactly the same rule as src/predict.py
#      (cut-off 0.70, fraud guard 0.20, empty input -> a person)
#   3. explains the decision in one plain sentence
#
# WHY separate from the page: the tests and the golden check import this file,
# and they should not start a web server. The page is demo/streamlit_app.py.

import re
import sys
import warnings
from pathlib import Path

import joblib
import numpy as np

# src/ holds settings.py and operating_point.py, the same files predict.py uses
ROOT = Path(__file__).resolve().parent.parent   # the repo root (this file is in demo/)
sys.path.insert(0, str(ROOT / "src"))
from settings import QUEUES, HUMAN, BASELINE_MODEL, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD
from operating_point import intents_to_queues, decide


# ---------------------------------------------------------------
# 1. Load the saved model
# ---------------------------------------------------------------
# WHY warnings -> errors: if a different scikit-learn version loads this file,
# it only WARNS and may then give slightly different numbers. A demo that
# refuses to start is better than a demo that quietly gives wrong answers.
# Only THAT warning is turned into an error, so a harmless notice from another
# library cannot stop the demo.
from sklearn.exceptions import InconsistentVersionWarning
with warnings.catch_warnings():
    warnings.simplefilter("error", InconsistentVersionWarning)
    model = joblib.load(BASELINE_MODEL)


# ---------------------------------------------------------------
# 2. One plain sentence that explains a decision
# ---------------------------------------------------------------
def reason_for(probs):
    """probs = the 7 queue chances of one message, in the order of QUEUES."""
    top = int(np.argmax(probs))
    top_queue = QUEUES[top]
    top_chance = probs[top]
    fraud_chance = probs[QUEUES.index("FRAUD")]

    if top_chance < BASELINE_THRESHOLD:
        return (f"A person reads it: the top queue {top_queue} is only {top_chance:.2f}, "
                f"below the {BASELINE_THRESHOLD:.2f} cut-off.")
    if top_queue != "FRAUD" and fraud_chance >= BASELINE_FRAUD_GUARD:
        return (f"A person reads it: the top queue is {top_queue}, but the fraud chance is "
                f"{fraud_chance:.2f}, at or above the {BASELINE_FRAUD_GUARD:.2f} fraud guard.")
    return (f"Sent: the top queue {top_queue} is {top_chance:.2f}, at or above the "
            f"{BASELINE_THRESHOLD:.2f} cut-off, and there is no fraud hint.")


# ---------------------------------------------------------------
# 3. Route one message (same steps as route() in src/predict.py)
# ---------------------------------------------------------------
def route_with_details(message):
    """Returns (decision, chances for the 7 queues, reason)."""
    # Guardrail: no letters or digits at all -> it can never be routed safely
    if not re.search(r"[a-zA-Z0-9]", message or ""):
        return HUMAN, {}, "A person reads it: the message has no letters or digits."

    intent_probs = model.predict_proba([message])                   # 1 row, 77 columns
    queue_probs = intents_to_queues(intent_probs, model.classes_)[0]  # 7 numbers
    decision, confidence = decide(queue_probs, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD)

    chances = {queue: float(p) for queue, p in zip(QUEUES, queue_probs)}
    return decision, chances, reason_for(queue_probs)

