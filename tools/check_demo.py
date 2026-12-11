# Golden check for the live demo.
# Routes all 1,595 validation messages through demo/router.py and compares every answer
# with the predictions saved at v1-freeze (results/val/baseline.csv).
#
# WHY: the demo must never disagree with the frozen model. If scikit-learn,
# numpy or the code changes the answers, even by one message, this check fails
# and we do not publish.
#
# Run:  python tools/check_demo.py      (exit code 0 = all match, 1 = mismatch)

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "demo"))
import router as app   # demo/router.py

# ---------------------------------------------------------------
# 1. The messages and the saved answers
# ---------------------------------------------------------------
val = pd.read_csv(ROOT / "data" / "splits" / "val.csv")
saved = pd.read_csv(ROOT / "results" / "val" / "baseline.csv")
saved = saved.rename(columns={"queue": "saved_queue", "confidence": "saved_confidence"})
both = val[["id", "text"]].merge(saved, on="id")
print("Messages to check:", len(both))

# ---------------------------------------------------------------
# 2. Route each one through the demo and compare
# ---------------------------------------------------------------
mismatches = []
for row in both.itertuples():
    decision, chances, reason = app.route_with_details(row.text)
    top_chance = round(max(chances.values()), 4) if chances else 0.0
    if decision != row.saved_queue or abs(top_chance - row.saved_confidence) > 1e-4:
        mismatches.append((row.id, row.saved_queue, row.saved_confidence, decision, top_chance))

# ---------------------------------------------------------------
# 3. Report
# ---------------------------------------------------------------
print(f"{len(both) - len(mismatches)} of {len(both)} match")
for m in mismatches[:20]:
    print("  MISMATCH", m)
sys.exit(1 if mismatches else 0)
