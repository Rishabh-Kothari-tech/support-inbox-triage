"""TF-IDF plus logistic regression: the classical baseline (R2, R4).

Pipeline for one message:
  text -> TF-IDF vector (words and word pairs) -> logistic regression over the
  77 intents -> softmax probabilities -> summed into the 7 queues using the
  client's official map -> decision rule (threshold and fraud guard) -> queue or HUMAN.

Commands (run from the repository root):
  python src/baseline.py train   --train data/splits/train.csv
  python src/baseline.py predict --input data/splits/val.csv --out results/val/baseline.csv

`predict` also writes the 7 queue probabilities next to the predictions
(results/val/baseline_probs.csv) so the trade-off chart can sweep thresholds
without retraining.
"""
import argparse
import csv
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from settings import (BASELINE_FRAUD_GUARD, BASELINE_MODEL, BASELINE_THRESHOLD,
                      HUMAN, INTENT_MAP, OOS, QUEUES, SEED)


def load_intent_map(path=INTENT_MAP):
    """intent -> queue, exactly as the client supplied it."""
    with open(path, newline="", encoding="utf-8") as f:
        return {r["intent"]: r["queue"] for r in csv.DictReader(f)}


def train(train_path):
    df = pd.read_csv(train_path)
    # Train on the 77 intents. Out-of-scope rows carry no intent, so they are
    # left out: the threshold, not a class, decides what goes to a person.
    df = df[df["queue"] != OOS].dropna(subset=["intent", "text"])

    model = Pipeline([
        # Word pairs (ngram_range 1-2) let "not recognised" count as one feature.
        # sublinear_tf dampens a word repeated many times in one message.
        ("tfidf", TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True, min_df=1)),
        ("clf", LogisticRegression(max_iter=2000, C=10.0, random_state=SEED)),
    ])
    model.fit(df["text"], df["intent"])

    out = Path(BASELINE_MODEL)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out)
    print(f"Trained on {len(df)} messages, {df['intent'].nunique()} intents -> {out}")


def queue_probabilities(model, texts):
    """77 intent probabilities summed into 7 queue probabilities, one row per message."""
    intent_map = load_intent_map()
    intent_probs = model.predict_proba(texts)
    queue_probs = np.zeros((len(texts), len(QUEUES)))
    for j, intent in enumerate(model.classes_):
        queue_probs[:, QUEUES.index(intent_map[intent])] += intent_probs[:, j]
    return queue_probs


def decide(probs, threshold, fraud_guard):
    """The operating point: turn 7 queue probabilities into one queue or HUMAN.

    1. Pick the most likely queue.
    2. If its probability is below the threshold, a person reads the message.
    3. Fraud guard: if the top queue is not FRAUD but FRAUD still has at least
       `fraud_guard` probability, a person reads it, because a fraud message
       in a non-fraud queue costs the bank Rs 2,040.
    """
    top = int(np.argmax(probs))
    p_top = float(probs[top])
    p_fraud = float(probs[QUEUES.index("FRAUD")])
    if p_top < threshold:
        return HUMAN, p_top
    if QUEUES[top] != "FRAUD" and p_fraud >= fraud_guard:
        return HUMAN, p_top
    return QUEUES[top], p_top


def predict(input_path, out_path):
    model = joblib.load(BASELINE_MODEL)
    df = pd.read_csv(input_path)
    texts = df["text"].fillna("").astype(str).tolist()
    probs = queue_probabilities(model, texts)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    decisions = [decide(p, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD) for p in probs]
    pd.DataFrame({
        "id": df["id"],
        "queue": [q for q, _ in decisions],
        "confidence": [round(c, 4) for _, c in decisions],
    }).to_csv(out_path, index=False)

    probs_path = Path(out_path).with_name(Path(out_path).stem + "_probs.csv")
    prob_df = pd.DataFrame(probs, columns=QUEUES).round(6)
    prob_df.insert(0, "id", df["id"])
    prob_df.to_csv(probs_path, index=False)
    print(f"Predicted {len(df)} messages at threshold {BASELINE_THRESHOLD}, "
          f"fraud guard {BASELINE_FRAUD_GUARD} -> {out_path} (+ {probs_path.name})")


def main():
    parser = argparse.ArgumentParser(description="TF-IDF + logistic regression baseline")
    sub = parser.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("--train", required=True)
    p = sub.add_parser("predict")
    p.add_argument("--input", required=True)
    p.add_argument("--out", required=True)
    args = parser.parse_args()

    if args.cmd == "train":
        train(args.train)
    else:
        predict(args.input, args.out)


if __name__ == "__main__":
    main()