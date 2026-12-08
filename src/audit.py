"""Numbers for docs/DATA_AUDIT.md. Run from the repository root:  python src/audit.py

Prints counts, lengths, repeats and conflicts, overlaps and an India-vocabulary check, and writes
data/audit_sample_50.csv (50 training messages drawn with AUDIT_SEED) for the two-person label read.
"""
import csv
import random
import re
import statistics
from collections import Counter, defaultdict

from data import norm, read_csv
from settings import FROZEN, INTENT_MAP, RAW_TRAIN, ROOT, TRAIN_SPLIT, VAL_SPLIT

AUDIT_SEED = 7
INDIA_TERMS = ["upi", "rupee", "rupees", "rs", "inr", "kyc", "aadhaar", "pan", "neft", "imps", "rtgs",
               "paytm", "gpay", "phonepe", "ifsc", "otp", "pound", "pounds", "euro", "euros", "gbp", "uk"]


def pct(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


def main():
    imap = {r["intent"]: r["queue"] for r in read_csv(INTENT_MAP)}
    raw = read_csv(RAW_TRAIN)
    test = read_csv(FROZEN)

    print("== 2. Counts and balance")
    per_intent = Counter(r["category"] for r in raw)
    ranked = per_intent.most_common()
    print("Smallest 5 intents:", ranked[-5:][::-1])
    print("Largest 5 intents:", ranked[:5])
    print("Median per intent:", statistics.median(per_intent.values()))
    tq = Counter(imap[r["category"]] for r in raw)
    fq = Counter(r["queue"] for r in test)
    print(f"{'queue':12s}{'train':>8s}{'train %':>9s}{'frozen':>8s}{'frozen %':>10s}{'intents':>9s}")
    intents_per_q = Counter(imap.values())
    for q in ["FRAUD", "CARDS", "CHARGES", "TRANSFERS", "TOPUPS", "ACCOUNT", "CASH", "OUT_OF_SCOPE"]:
        print(f"{q:12s}{tq[q]:8d}{tq[q] / len(raw):9.1%}{fq[q]:8d}{fq[q] / len(test):10.1%}{intents_per_q.get(q, 0):9d}")

    print("\n== 3. Message length (words)")
    lens = [len(r["text"].split()) for r in raw]
    print(f"min {min(lens)}, median {statistics.median(lens)}, p95 {pct(lens, 0.95)}, max {max(lens)}")
    by_len = sorted(raw, key=lambda r: len(r["text"].split()))
    print("Five shortest:", [(r["text"], r["category"]) for r in by_len[:5]])
    print("Five longest:", [(r["text"][:90] + "...", r["category"]) for r in by_len[-5:]])

    print("\n== 4. Repeats and conflicts (after normalising)")
    groups = defaultdict(set)
    counts = Counter()
    for r in raw:
        groups[norm(r["text"])].add(r["category"])
        counts[norm(r["text"])] += 1
    repeats = sum(c - 1 for c in counts.values() if c > 1)
    conflicts = {t: sorted(i) for t, i in groups.items() if len(i) > 1}
    print(f"Repeated rows: {repeats} (texts that occur more than once: {sum(c > 1 for c in counts.values())})")
    print(f"Texts with two or more intents: {len(conflicts)}")
    for t, i in list(conflicts.items())[:10]:
        print(f"  '{t}' -> {i}")
    qconf = {t: i for t, i in conflicts.items() if len({imap[x] for x in i}) > 1}
    print(f"...of which map to different queues: {len(qconf)}")

    print("\n== 5. Overlaps")
    tr, va = read_csv(TRAIN_SPLIT), read_csv(VAL_SPLIT)
    fz = {norm(r["text"]) for r in test}
    overlap = [r for r in tr if norm(r["text"]) in fz]
    print(f"train {len(tr)}, val {len(va)}; training rows whose text is in the frozen test: {len(overlap)}")
    for r in overlap[:5]:
        print("  ", r["text"])
    vq = Counter(r["queue"] for r in va)
    print("Validation queue mix:", dict(vq))

    print("\n== 7. India vocabulary in Banking77 train (rows containing the word)")
    tokens = [set(norm(r["text"]).split()) for r in raw]
    for w in INDIA_TERMS:
        print(f"  {w}: {sum(w in t for t in tokens)}")

    rng = random.Random(AUDIT_SEED)
    sample = rng.sample(tr, 50)
    path = ROOT / "data" / "audit_sample_50.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "text", "intent", "queue", "member_1", "member_2", "note"])
        for r in sample:
            w.writerow([r["id"], r["text"], r["intent"], r["queue"], "", "", ""])
    print(f"\nWrote {path.relative_to(ROOT)} (seed {AUDIT_SEED}) for the 50-message label read")


if __name__ == "__main__":
    main()
