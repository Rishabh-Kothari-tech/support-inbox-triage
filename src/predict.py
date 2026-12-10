# Route one support message: the system as the bank's helpdesk would use it
# (requirement R7, demo steps D1, D2, D3)
#
# Run from the repo root:
#     python src/predict.py "someone used my card without permission"
#     python src/predict.py                 -> type messages one by one, empty line to stop
#
# It loads the SAVED baseline model (no training), turns the message into
# 7 queue probabilities, and applies our operating point (threshold + fraud guard).
# Output: one of the 7 queues, or HUMAN, with a confidence.

import re
import sys
import subprocess
import joblib

from settings import BASELINE_MODEL, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD, HUMAN
from operating_point import intents_to_queues, decide


# ---------------------------------------------------------------
# 1. Load the saved model once (trained earlier by src/baseline.py)
# ---------------------------------------------------------------
model = joblib.load(BASELINE_MODEL)


# ---------------------------------------------------------------
# 2. Route one message
# ---------------------------------------------------------------
def route(message):
    """Returns (queue or HUMAN, confidence) for one message."""
    # Guardrail: empty input, or input with no letters or digits at all,
    # can never be routed safely, so a person reads it.
    if not re.search(r'[a-zA-Z0-9]', message or ''):
        return HUMAN, 0.0

    intent_probs = model.predict_proba([message])                  # 1 row, 77 columns
    queue_probs = intents_to_queues(intent_probs, model.classes_)   # 1 row, 7 columns
    queue, confidence = decide(queue_probs[0], BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD)
    return queue, float(confidence)


def show(message):
    queue, confidence = route(message)
    print(f'{queue:<10} confidence {confidence:.2f}   <- "{message}"')


# ---------------------------------------------------------------
# 3. Say which version of the repository is answering (useful at the demo)
# ---------------------------------------------------------------
try:
    version = subprocess.run(['git', 'describe', '--tags', '--always'],
                             capture_output=True, text=True).stdout.strip()
except Exception:
    version = 'unknown'
print(f'Baseline model, threshold {BASELINE_THRESHOLD}, fraud guard {BASELINE_FRAUD_GUARD}, version {version}')


# ---------------------------------------------------------------
# 4. One message from the command line, or type messages one by one
# ---------------------------------------------------------------
if len(sys.argv) > 1:
    show(' '.join(sys.argv[1:]))
else:
    print('Type a message and press Enter. Type "quit" to stop.')
    while True:
        try:
            message = input('> ')
        except EOFError:
            break
        if message.strip().lower() == 'quit':
            break
        show(message)
