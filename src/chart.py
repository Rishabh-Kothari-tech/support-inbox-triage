"""Regenerate the threshold trade-off chart with one command (R4, D5).

  python src/chart.py --gold data/splits/val.csv --probs results/val/baseline_probs.csv --name baseline

For each threshold from 0.30 to 0.99 it applies the same decision rule as
baseline.py (with the fraud guard from src/settings.py), counts the
client's terms the same way client/accept.py does, and draws them.
Writes results/<name>_tradeoff.png and results/val/<name>_sweep.csv.
The numbers we REPORT always come from client/accept.py; this sweep is for
choosing the operating point.
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from baseline import decide
import settings
from settings import QUEUES


def sweep(gold, probs, fraud_guard, thresholds):
    rows = []
    for t in thresholds:
        pred = [decide(p, t, fraud_guard)[0] for p in probs]
        n = len(gold)
        auto = [(g, q) for g, q in zip(gold, pred) if q != "HUMAN"]
        mis = sum(1 for g, q in auto if g != q)
        fraud_missed = sum(1 for g, q in zip(gold, pred) if g == "FRAUD" and q not in ("HUMAN", "FRAUD"))
        oos_auto = sum(1 for g, q in zip(gold, pred) if g == "OUT_OF_SCOPE" and q != "HUMAN")
        humans = n - len(auto)
        cost = (40 * mis + 12 * humans + 2000 * fraud_missed) / n * 1000
        rows.append({
            "threshold": round(t, 2),
            "auto_share": len(auto) / n,
            "misroute_rate": mis / len(auto) if auto else 0.0,
            "fraud_missed": fraud_missed,
            "fraud_total": gold.count("FRAUD"),
            "oos_auto": oos_auto,
            "oos_total": gold.count("OUT_OF_SCOPE"),
            "cost_per_1000": cost,
        })
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", required=True)
    parser.add_argument("--probs", required=True)
    parser.add_argument("--name", default="baseline")
    args = parser.parse_args()

    # Each model has its own operating point in src/settings.py, e.g. BASELINE_THRESHOLD.
    prefix = args.name.upper()
    cfg = {"threshold": getattr(settings, f"{prefix}_THRESHOLD"),
           "fraud_guard": getattr(settings, f"{prefix}_FRAUD_GUARD")}
    gold_df = pd.read_csv(args.gold)
    prob_df = pd.read_csv(args.probs)
    merged = gold_df[["id", "queue"]].merge(prob_df, on="id", validate="one_to_one")
    gold = merged["queue"].tolist()
    probs = merged[QUEUES].to_numpy()

    df = sweep(gold, probs, cfg["fraud_guard"], np.arange(0.30, 1.00, 0.01))
    Path("results/val").mkdir(parents=True, exist_ok=True)
    df.to_csv(f"results/val/{args.name}_sweep.csv", index=False)

    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
    panels = [
        ("auto_share", "Auto-routed share", 0.70, "min 70%"),
        ("misroute_rate", "Misroutes among auto-routed", 0.03, "max 3%"),
        ("fraud_missed", "Fraud auto-routed to a wrong queue", None, None),
        ("cost_per_1000", "Cost per 1,000 messages (Rs)", 12000, "Rs 12,000"),
    ]
    for ax, (col, title, limit, label) in zip(axes.flat, panels):
        ax.plot(df["threshold"], df[col], color="#2563eb")
        if limit is not None:
            ax.axhline(limit, color="#dc2626", linestyle="--", linewidth=1, label=label)
            ax.legend(loc="best", fontsize=8)
        ax.axvline(cfg["threshold"], color="#6b7280", linestyle=":", linewidth=1)
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.3)
    for ax in axes[1]:
        ax.set_xlabel("Confidence threshold")
    fig.suptitle(f"{args.name}: threshold trade-off on validation "
                 f"(fraud guard {cfg['fraud_guard']}, dotted line = chosen threshold {cfg['threshold']})",
                 fontsize=11)
    fig.tight_layout()
    out = Path(f"results/{args.name}_tradeoff.png")
    fig.savefig(out, dpi=120)
    print(f"Wrote {out} and results/val/{args.name}_sweep.csv")

    ok = df[(df.auto_share >= 0.70) & (df.misroute_rate <= 0.03)
            & (df.fraud_missed <= np.floor(df.fraud_total * 4 / 240))
            & (df.oos_auto <= np.floor(df.oos_total * 0.10)) & (df.cost_per_1000 < 12000)]
    if len(ok):
        print(f"Thresholds passing every term on validation: {ok.threshold.min():.2f} to {ok.threshold.max():.2f}")
    else:
        print("No threshold passes every term on validation; read the sweep CSV to see which term binds.")


if __name__ == "__main__":
    main()