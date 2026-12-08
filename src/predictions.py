"""Helpers for predictions files, shared by every system (keyword router, baseline, neural).

A predictions file is what client/accept.py reads: a CSV with columns id,queue,confidence,
one row per gold id, each queue one of the seven queues or HUMAN.

Import these in your own scripts:
  from predictions import read_rows, queue_probs_from_intents, decide, write_predictions

Or use the command line, from the repository root:
  python src/predictions.py check --pred results/val/baseline.csv --gold data/splits/val.csv
      checks a predictions file before you score it, and says exactly what is wrong
  python src/predictions.py fingerprint
      prints the fingerprint of data/splits/val.csv and compares it with the one in src/settings.py
"""
import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path

from settings import HUMAN, INTENT_MAP, QUEUES, ROOT, VAL_FINGERPRINT, VAL_SPLIT

ALLOWED = set(QUEUES) | {HUMAN}


def read_rows(path):
    """Read a CSV into a list of dicts."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_intent_map():
    """The official intent -> queue map from client/intent_to_queue.csv."""
    return {r["intent"]: r["queue"] for r in read_rows(INTENT_MAP)}


def queue_probs_from_intents(intent_probs, intent_names, intent_map=None):
    """Sum intent probabilities into the seven queue probabilities (brief p. 10).

    intent_probs: one row of probabilities, in the same order as intent_names.
    Returns a dict {queue: probability}.
    """
    intent_map = intent_map or load_intent_map()
    probs = {q: 0.0 for q in QUEUES}
    for name, p in zip(intent_names, intent_probs):
        probs[intent_map[name]] += float(p)
    return probs


def has_letters(text):
    """Empty or nonsense input (no letters at all) always goes to a person."""
    return bool(re.search(r"[A-Za-z]", text or ""))


def decide(text, queue_probs, threshold):
    """Turn queue probabilities into one decision: (queue or HUMAN, confidence).

    The top queue is auto-routed only when its probability is at least the threshold.
    Any fraud rule belongs to the operating-point owner and is applied on top of this.
    """
    queue = max(queue_probs, key=queue_probs.get)
    conf = queue_probs[queue]
    if not has_letters(text) or conf < threshold:
        return HUMAN, conf
    return queue, conf


def write_predictions(path, ids, queues, confidences):
    """Write a predictions file that client/accept.py accepts, and refuse anything it would refuse."""
    if not (len(ids) == len(queues) == len(confidences)):
        sys.exit("STOP: ids, queues and confidences must have the same length.")
    bad = sorted({q for q in queues if q not in ALLOWED})
    if bad:
        sys.exit(f"STOP: unknown queue values {bad}. Allowed: {sorted(ALLOWED)}")
    if len(set(ids)) != len(ids):
        sys.exit("STOP: repeated ids in the predictions.")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "queue", "confidence"])
        for i, q, c in zip(ids, queues, confidences):
            w.writerow([i, q, f"{float(c):.4f}"])
    print(f"Wrote {len(ids)} predictions to {path}")


def check(pred_path, gold_path):
    """Return a list of problems; an empty list means the scorer will accept the file."""
    gold = [r["id"] for r in read_rows(gold_path)]
    rows = read_rows(pred_path)
    problems = []
    if not rows or not {"id", "queue"} <= set(rows[0]):
        return ["needs the columns id and queue"]
    ids = [r["id"] for r in rows]
    missing, extra = set(gold) - set(ids), set(ids) - set(gold)
    if missing:
        problems.append(f"{len(missing)} gold ids have no prediction, e.g. {sorted(missing)[:3]}")
    if extra:
        problems.append(f"{len(extra)} ids are not in the gold file, e.g. {sorted(extra)[:3]}")
    if len(set(ids)) != len(ids):
        problems.append(f"{len(ids) - len(set(ids))} repeated ids")
    bad = sorted({r["queue"] for r in rows if r["queue"] not in ALLOWED})
    if bad:
        problems.append(f"unknown queue values {bad}")
    return problems


def fingerprint(path=VAL_SPLIT):
    """SHA-256 of the (id, text) pairs of a split, independent of line endings (Windows or Linux checkout)."""
    h = hashlib.sha256()
    for r in sorted(read_rows(path), key=lambda r: r["id"]):
        text = r["text"].replace("\r\n", "\n")
        h.update(f"{r['id']}\t{text}\n".encode("utf-8"))
    return h.hexdigest()


def save_fingerprint(value):
    """Write the fingerprint into src/settings.py, once, when the split is frozen."""
    settings = ROOT / "src" / "settings.py"
    text = settings.read_text(encoding="utf-8")
    new = re.sub(r'VAL_FINGERPRINT = ".*"', f'VAL_FINGERPRINT = "{value}"', text)
    settings.write_text(new, encoding="utf-8")
    print(f"Saved VAL_FINGERPRINT = {value} in src/settings.py")


def main():
    p = argparse.ArgumentParser(description="Predictions-file helpers")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check a predictions file before scoring it")
    c.add_argument("--pred", required=True)
    c.add_argument("--gold", default=str(VAL_SPLIT))
    f = sub.add_parser("fingerprint", help="has the validation split changed?")
    f.add_argument("--save", action="store_true", help="record the current fingerprint in src/settings.py")
    a = p.parse_args()

    if a.cmd == "check":
        problems = check(a.pred, a.gold)
        for prob in problems:
            print("FAIL", prob)
        print("OK: the scorer will accept this file" if not problems else f"{len(problems)} problem(s)")
        sys.exit(1 if problems else 0)

    value = fingerprint()
    print(f"data/splits/val.csv fingerprint: {value}")
    if a.save:
        save_fingerprint(value)
    elif value == VAL_FINGERPRINT:
        print("PASS: the validation split is unchanged since it was frozen")
    else:
        print(f"FAIL: src/settings.py records {VAL_FINGERPRINT}")
        sys.exit(1)


if __name__ == "__main__":
    main()
