"""Start or refresh docs/ERROR_SHEET.csv from a system's validation predictions (requirement R5).

Rule, written down before reading any row: take the misroutes (auto-routed messages whose queue
differs from the gold queue, out of scope included), sort by confidence from highest to lowest,
break ties in a fixed random order (seed SEED from src/settings.py, so a system whose confidences tie,
such as the keyword router, still gives a spread of queues rather than the first ids), and keep the first ERROR_SHEET_ROWS (30, set in src/settings.py).

Run from the repository root:
  python src/error_sheet.py --pred results/val/baseline.csv
The sheet is refused if any row already has a cause tag, so tagged work is never overwritten;
pass --force only when the team agrees to start again.
"""
import argparse
import csv
import random
import sys

from predictions import read_rows
from settings import ERROR_SHEET, ERROR_SHEET_ROWS, HUMAN, SEED, VAL_SPLIT

COLUMNS = ["id", "text", "gold_queue", "predicted_queue", "confidence", "cause_tag", "note", "reviewer"]


def misroutes(gold_rows, pred_rows):
    """Auto-routed rows whose predicted queue is not the gold queue."""
    gold = {r["id"]: r for r in gold_rows}
    out = []
    for p in pred_rows:
        g = gold[p["id"]]
        if p["queue"] != HUMAN and p["queue"] != g["queue"]:
            out.append({"id": p["id"], "text": g["text"], "gold_queue": g["queue"],
                        "predicted_queue": p["queue"], "confidence": float(p.get("confidence") or 0)})
    return out


def select(rows, n=ERROR_SHEET_ROWS):
    """The n most confident misroutes; ties keep a fixed random order (seeded, so it is reproducible)."""
    rows = sorted(rows, key=lambda r: r["id"])
    random.Random(SEED).shuffle(rows)
    return sorted(rows, key=lambda r: -r["confidence"])[:n]


def main():
    p = argparse.ArgumentParser(description="Fill the error sheet with the most confident validation misroutes")
    p.add_argument("--pred", required=True, help="validation predictions, e.g. results/val/baseline.csv")
    p.add_argument("--gold", default=str(VAL_SPLIT))
    p.add_argument("--n", type=int, default=ERROR_SHEET_ROWS)
    p.add_argument("--force", action="store_true", help="overwrite a sheet that already has cause tags")
    a = p.parse_args()

    if ERROR_SHEET.exists():
        existing = read_rows(ERROR_SHEET)
        if any(r.get("cause_tag") for r in existing) and not a.force:
            sys.exit("STOP: docs/ERROR_SHEET.csv already has cause tags. Use --force only if the team agrees.")

    all_mis = misroutes(read_rows(a.gold), read_rows(a.pred))
    chosen = select(all_mis, a.n)
    fraud = sum(r["gold_queue"] == "FRAUD" for r in all_mis)
    oos = sum(r["gold_queue"] == "OUT_OF_SCOPE" for r in all_mis)
    with open(ERROR_SHEET, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for r in chosen:
            w.writerow({**r, "confidence": f"{r['confidence']:.4f}", "cause_tag": "", "note": "", "reviewer": ""})
    print(f"{len(all_mis)} misroutes in {a.pred} ({fraud} fraud sent to a wrong queue, {oos} out of scope "
          f"auto-routed). Wrote the {len(chosen)} most confident to {ERROR_SHEET}")


if __name__ == "__main__":
    main()
