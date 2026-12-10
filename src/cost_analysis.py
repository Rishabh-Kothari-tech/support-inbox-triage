"""Plot the committed validation sweeps with the client's exact cost and terms."""

import csv
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import settings

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from client.accept import COST_HUMAN, COST_MISROUTE, COST_FRAUD_MISSED, verdicts


def sweep_points(rows, reference):
    """Recover integer counts from the sweep's full-precision rates."""
    points = []
    n = reference["n"]
    for row in rows:
        auto = round(float(row["auto_share"]) * n)
        mis = round(float(row["misroute_rate"]) * auto)
        fraud_missed = int(row["fraud_missed"])
        oos_auto = int(row["oos_auto"])
        humans = n - auto
        cost = (COST_MISROUTE * mis + COST_HUMAN * humans
                + COST_FRAUD_MISSED * fraud_missed) / n * 1000
        if round(cost) != int(row["cost_per_1000"]):
            raise ValueError(f'Sweep cost mismatch at threshold {row["threshold"]}')
        counts = {
            "n": n, "auto": auto, "mis": mis, "humans": humans,
            "fraud": reference["fraud"], "fraud_missed": fraud_missed,
            "oos": reference["oos"], "oos_auto": oos_auto, "cost": cost,
        }
        passes = all(ok for _, _, _, ok in verdicts(counts) if ok is not None)
        points.append((float(row["threshold"]), cost, passes))
    return sorted(points)


def read_sweep(directory, name):
    reference = json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))
    with (directory / f"{name}_sweep.csv").open(encoding="utf-8", newline="") as file:
        return sweep_points(csv.DictReader(file), reference), reference


def plot_costs(series, output):
    fig, ax = plt.subplots(figsize=(9, 5.2), layout="constrained")
    for label, colour, chosen, points, reference in series:
        selected = [p for p in points if math.isclose(p[0], chosen)]
        if len(selected) != 1 or (
            round(selected[0][1], 2) != reference["cost"]
            or selected[0][2] != reference["all_terms_pass"]
        ):
            raise ValueError(f"{label}: selected point differs from scorer JSON")
        ax.plot([p[0] for p in points], [p[1] for p in points], color=colour, label=label)
        for passes, marker in ((True, "o"), (False, "x")):
            group = [p for p in points if p[2] == passes]
            ax.scatter([p[0] for p in group], [p[1] for p in group],
                       color=colour, marker=marker, s=19)
        threshold, cost, _ = selected[0]
        ax.scatter(threshold, cost, marker="*", s=175, color=colour,
                   edgecolors="black", linewidths=0.5, zorder=5)
        ax.annotate(f"{threshold:.2f}", (threshold, cost), xytext=(3, -15),
                    textcoords="offset points", color=colour)
    ax.axhline(COST_HUMAN * 1000, color="#555555", linestyle="--",
               label="Manual routing (INR 12,000)")
    for marker, label in (("o", "Meets all five terms"), ("x", "Fails a term"),
                          ("*", "Selected threshold")):
        ax.scatter([], [], color="#333333", marker=marker, label=label)
    ax.set(title="Validation routing cost by confidence threshold",
           xlabel="Confidence threshold", ylabel="Cost per 1,000 messages (INR)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(ncol=2, fontsize=9)
    fig.savefig(output, dpi=170)
    plt.close(fig)


def main():
    directory = ROOT / "results" / "val"
    systems = (
        ("baseline", "TF-IDF + logistic regression", "#155a93", settings.BASELINE_THRESHOLD),
        ("neural", "Mean-embedding neural model", "#a4471b", settings.NEURAL_THRESHOLD),
    )
    series = []
    for name, label, colour, chosen in systems:
        points, reference = read_sweep(directory, name)
        series.append((label, colour, chosen, points, reference))
    path = ROOT / "results" / "cost_comparison.png"
    plot_costs(series, path)
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
