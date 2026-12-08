"""The bank's current keyword router, built from client/keyword_rules.csv.

Rules are tried in their 'order' column; the first rule whose pattern matches
the message decides the queue. If no rule matches, the message goes to HUMAN.
The router has no confidence, so every routed message gets confidence 1.0
and every HUMAN message gets 0.0.

Usage (from the repository root):
    python src/keyword_router.py --input data/splits/val.csv --out results/val/keyword.csv
"""
import argparse
import csv
import re
from pathlib import Path

RULES_FILE = Path("client/keyword_rules.csv")


def load_rules(path=RULES_FILE):
    """Read the rules, sort them by order, and compile each regex once."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: int(r["order"]))
    # IGNORECASE so "Stolen" and "ATM" match the lowercase patterns.
    return [(r["queue"], re.compile(r["pattern"], re.IGNORECASE)) for r in rows]


def route(text, rules):
    """Return (queue, confidence) for one message: first match wins."""
    for queue, pattern in rules:
        if pattern.search(text or ""):
            return queue, 1.0
    return "HUMAN", 0.0


def main():
    parser = argparse.ArgumentParser(description="Run the bank's keyword router")
    parser.add_argument("--input", required=True, help="CSV with id and text columns")
    parser.add_argument("--out", required=True, help="predictions CSV: id,queue,confidence")
    args = parser.parse_args()

    rules = load_rules()
    with open(args.input, newline="", encoding="utf-8") as f:
        messages = list(csv.DictReader(f))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "queue", "confidence"])
        for m in messages:
            queue, confidence = route(m["text"], rules)
            writer.writerow([m["id"], queue, confidence])

    print(f"Routed {len(messages)} messages -> {args.out}")


if __name__ == "__main__":
    main()