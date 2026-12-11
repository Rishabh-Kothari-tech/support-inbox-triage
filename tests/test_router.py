# Tests for the live demo routing logic (demo/router.py).
# Run:  python -m pytest tests/test_router.py -q
# WHY: the demo must give exactly the same answers as src/predict.py at v1-freeze.

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "demo"))
sys.path.insert(0, str(ROOT / "src"))

import router as app   # demo/router.py
from settings import QUEUES, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD
from operating_point import intents_to_queues, decide

NO_TEXT_REASON = "A person reads it: the message has no letters or digits."


def predict_py_answer(message):
    """The same steps as route() in src/predict.py, written out here."""
    intent_probs = app.model.predict_proba([message])
    queue_probs = intents_to_queues(intent_probs, app.model.classes_)
    queue, confidence = decide(queue_probs[0], BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD)
    return queue


def test_fraud_message():
    decision, chances, reason = app.route_with_details('someone used my card without my permission')
    assert decision == 'FRAUD'
    assert round(chances['FRAUD'], 2) == 0.95
    assert reason.startswith('Sent:')


def test_empty_and_symbols():
    for message in ['', '   ', '?!?', '🙂🙂']:
        assert app.route_with_details(message) == ('HUMAN', {}, NO_TEXT_REASON)


def test_matches_predict_py():
    for message in ['someone used my card without my permission',
                    'how do I change my address',
                    'where do eggs come from']:
        decision, chances, reason = app.route_with_details(message)
        assert decision == predict_py_answer(message)


def test_chances_sum_to_one():
    decision, chances, reason = app.route_with_details('my card has not arrived yet')
    assert set(chances) == set(QUEUES)
    assert abs(sum(chances.values()) - 1) < 1e-6


def test_long_message():
    decision, chances, reason = app.route_with_details('card ' * 5000)
    assert decision in QUEUES + ['HUMAN']


def test_reason_texts():
    # One made-up chance vector for each rule (order: FRAUD, CARDS, CHARGES, TRANSFERS, TOPUPS, ACCOUNT, CASH)
    sent = np.array([0.02, 0.90, 0.02, 0.02, 0.02, 0.01, 0.01])
    low = np.array([0.05, 0.50, 0.30, 0.05, 0.05, 0.03, 0.02])
    guard = np.array([0.22, 0.75, 0.01, 0.01, 0.01, 0.0, 0.0])
    assert app.reason_for(sent) == "Sent: the top queue CARDS is 0.90, at or above the 0.70 cut-off, and there is no fraud hint."
    assert app.reason_for(low) == "A person reads it: the top queue CARDS is only 0.50, below the 0.70 cut-off."
    assert app.reason_for(guard) == "A person reads it: the top queue is CARDS, but the fraud chance is 0.22, at or above the 0.20 fraud guard."


def test_fraud_guard_on_real_message():
    # Find a real validation message that the fraud guard sends to a person, if there is one
    val = pd.read_csv(ROOT / 'data' / 'splits' / 'val.csv')
    probs = intents_to_queues(app.model.predict_proba(val['text']), app.model.classes_)
    for text, p in zip(val['text'], probs):
        top = QUEUES[int(np.argmax(p))]
        if p.max() >= BASELINE_THRESHOLD and top != 'FRAUD' and p[0] >= BASELINE_FRAUD_GUARD:
            decision, chances, reason = app.route_with_details(text)
            assert decision == 'HUMAN'
            assert 'fraud guard' in reason
            return
