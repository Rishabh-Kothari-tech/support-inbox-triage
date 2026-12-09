# The operating point: how 7 queue probabilities become ONE decision.
# Used by baseline.py, chart.py and (later) predict.py, so the rule lives in one place.

import csv
import numpy as np
from settings import QUEUES, HUMAN, INTENT_MAP


# The client's official map: intent -> queue (77 rows)
intent_to_queue = {}
for row in csv.DictReader(open(INTENT_MAP)):
    intent_to_queue[row['intent']] = row['queue']


def intents_to_queues(intent_probs, intent_names):
    """Add up the 77 intent probabilities into 7 queue probabilities.
    Example: FRAUD = P(lost_or_stolen_card) + P(compromised_card) + ..."""
    queue_probs = np.zeros((len(intent_probs), len(QUEUES)))
    for j, intent in enumerate(intent_names):
        queue = intent_to_queue[intent]
        queue_probs[:, QUEUES.index(queue)] += intent_probs[:, j]
    return queue_probs


def decide(probs, threshold, fraud_guard):
    """probs = the 7 queue probabilities of ONE message.
    Returns (queue or HUMAN, confidence)."""
    best = np.argmax(probs)
    best_queue = QUEUES[best]
    confidence = probs[best]
    p_fraud = probs[QUEUES.index('FRAUD')]

    # Rule 1: not confident enough -> a person reads it (costs Rs 12)
    if confidence < threshold:
        return HUMAN, confidence

    # Rule 2 (fraud guard): the model picked another queue, but fraud is still
    # possible -> a person reads it. A fraud message in a wrong queue costs Rs 2,040.
    if best_queue != 'FRAUD' and p_fraud >= fraud_guard:
        return HUMAN, confidence

    # Otherwise: auto-route to the best queue
    return best_queue, confidence