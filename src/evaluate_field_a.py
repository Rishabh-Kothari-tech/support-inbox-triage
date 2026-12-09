"""Predict field sample A with every saved model, without retraining (Stage 3, Data and Evaluation Owner).

Run from the repository root:
  python src/evaluate_field_a.py                 # every system whose saved model is present
  python src/evaluate_field_a.py --system baseline

For each system it loads the saved model and the operating point from src/settings.py, writes
results/field/a_<system>.csv (id,queue,confidence), checks the file against the scorer's contract,
and prints the official scoring command. The numbers always come from client/accept.py, never from here:
  python client/accept.py score --gold data/field_a.csv --pred results/field/a_<system>.csv --out results/field/a_<system>.json

Field sample A is never used for training or for choosing a threshold. This script only reads it.

Adding the neural model: when src/neural.py saves its model, add a loader to LOADERS that returns
(intent_names, function texts -> intent probability matrix) and the threshold settings it uses.
"""
import argparse
import sys
from pathlib import Path

import settings
from predictions import check, read_rows, write_predictions

FIELD_OUT = settings.ROOT / "results" / "field"


def baseline_loader():
    """TF-IDF plus logistic regression from models/baseline_v1.joblib, at the baseline operating point."""
    import joblib
    from operating_point import decide, intents_to_queues

    model = joblib.load(settings.BASELINE_MODEL)

    def route(texts):
        queue_probs = intents_to_queues(model.predict_proba(texts), model.classes_)
        return [decide(p, settings.BASELINE_THRESHOLD, settings.BASELINE_FRAUD_GUARD) for p in queue_probs]

    return route


# system name -> (files that must exist, loader). The neural entry is filled in once its files land.
LOADERS = {
    "baseline": ([settings.BASELINE_MODEL], baseline_loader),
}
EXPECTED_LATER = {
    "neural": "models/neural_v1.pt, models/neural_v1_vocab.json, src/neural.py and NEURAL_* settings in src/settings.py",
}


def run(system):
    needed, loader = LOADERS[system]
    missing = [str(Path(p).relative_to(settings.ROOT)) for p in needed if not Path(p).exists()]
    if missing:
        print(f"SKIP {system}: missing {missing}")
        return False
    rows = read_rows(settings.FIELD_A)
    texts = [r["text"] or "" for r in rows]
    decisions = loader()(texts)
    out = FIELD_OUT / f"a_{system}.csv"
    write_predictions(out, [r["id"] for r in rows], [q for q, _ in decisions], [c for _, c in decisions])
    problems = check(out, settings.FIELD_A)
    if problems:
        sys.exit(f"STOP: {out} would be refused by the scorer: {problems}")
    print(f"Score it: python client/accept.py score --gold data/field_a.csv --pred results/field/a_{system}.csv "
          f"--out results/field/a_{system}.json")
    return True


def main():
    p = argparse.ArgumentParser(description="Predict field sample A with the saved models")
    p.add_argument("--system", choices=sorted(LOADERS), help="one system; default is every system present")
    a = p.parse_args()
    for system in [a.system] if a.system else sorted(LOADERS):
        run(system)
    for system, files in EXPECTED_LATER.items():
        if system not in LOADERS:
            print(f"WAITING {system}: needs {files}")


if __name__ == "__main__":
    main()
