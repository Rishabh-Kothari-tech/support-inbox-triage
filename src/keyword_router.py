"""The bank's current keyword router, built from client/keyword_rules.csv (requirement R2).

Rules are tried in their 'order'; the first pattern that matches decides the queue.
No match means HUMAN. Matching is case-insensitive on the raw text.

Run from the repository root:
  python src/keyword_router.py --input data/splits/val.csv --out results/val/keyword.csv
"""
import argparse
import csv
import re
from pathlib import Path

from settings import HUMAN, KEYWORD_RULES


def load_rules(path=KEYWORD_RULES):
    with open(path, newline="", encoding="utf-8") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: int(r["order"]))
    return [(r["queue"], re.compile(r["pattern"], re.IGNORECASE)) for r in rows]


def route(text, rules):
    """Return (queue, confidence). The router has no probabilities, so a match is 1.0 and HUMAN is 0.0."""
    for queue, pattern in rules:
        if pattern.search(text or ""):
            return queue, 1.0
    return HUMAN, 0.0


def main():
    p = argparse.ArgumentParser(description="Route every message in a CSV with the bank's keyword rules")
    p.add_argument("--input", required=True, help="CSV with columns id,text")
    p.add_argument("--out", required=True, help="predictions CSV: id,queue,confidence")
    a = p.parse_args()
    rules = load_rules()
    with open(a.input, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "queue", "confidence"])
        for r in rows:
            q, c = route(r["text"], rules)
            w.writerow([r["id"], q, c])
    print(f"Routed {len(rows)} messages from {a.input} to {out}")


if __name__ == "__main__":
    main()
