"""Build the fixed, leak-free split of Banking77 train (requirement R1).

Run from the repository root:  python src/data.py

What it does, in order:
1. Reads Banking77 train and maps each intent to the bank's queue with client/intent_to_queue.csv.
2. Normalises text with the same rule as client/accept.py (lower case, punctuation to spaces,
   collapse spaces), so "repeat" means the same thing here and in the leak check.
3. Groups messages by normalised text, so every repeat of a text lands on the same side.
4. Drops any training text that also appears in a field sample (field samples are never trained on).
5. Puts VAL_FRACTION of the groups of each intent into validation (stratified by intent, fixed seed).
6. Adds the 100 out-of-scope validation messages (data/oos_val.csv) to validation.
7. Writes data/splits/train.csv and data/splits/val.csv with columns id,text,queue,intent,source.
"""
import csv
import random
import re
from collections import defaultdict

from settings import (FIELD_A, FIELD_B, INTENT_MAP, OOS_VAL, RAW_TRAIN, SEED, SPLIT_DIR,
                      TRAIN_SPLIT, VAL_FRACTION, VAL_SPLIT)

COLUMNS = ["id", "text", "queue", "intent", "source"]


def norm(text):
    """The client's normalisation rule, copied from client/accept.py."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", text.lower())).strip()


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)


def load_intent_map():
    return {r["intent"]: r["queue"] for r in read_csv(INTENT_MAP)}


def field_texts():
    texts = set()
    for path in (FIELD_A, FIELD_B):
        if path.exists():
            texts |= {norm(r["text"]) for r in read_csv(path)}
    return texts


def group_by_text(rows):
    """Map normalised text -> list of rows, so repeats stay together."""
    groups = defaultdict(list)
    for r in rows:
        groups[norm(r["text"])].append(r)
    return groups


def split_groups(groups, rng):
    """Stratify by intent: each group goes with the intent of its first row."""
    by_intent = defaultdict(list)
    for key in sorted(groups):
        by_intent[groups[key][0]["category"]].append(key)
    train_keys, val_keys = [], []
    for intent in sorted(by_intent):
        keys = by_intent[intent]
        rng.shuffle(keys)
        n_val = round(len(keys) * VAL_FRACTION)
        val_keys += keys[:n_val]
        train_keys += keys[n_val:]
    return train_keys, val_keys


def to_rows(keys, groups, intent_map, prefix):
    rows = []
    for key in keys:
        for r in groups[key]:
            rows.append({"text": r["text"], "intent": r["category"],
                         "queue": intent_map[r["category"]], "source": "banking77_train"})
    rows.sort(key=lambda r: (r["intent"], r["text"]))
    for i, r in enumerate(rows, 1):
        r["id"] = f"{prefix}{i:05d}"
    return rows


def main():
    intent_map = load_intent_map()
    raw = read_csv(RAW_TRAIN)
    banned = field_texts()
    kept = [r for r in raw if norm(r["text"]) not in banned]
    print(f"Banking77 train: {len(raw)} rows; dropped {len(raw) - len(kept)} that appear in a field sample")

    groups = group_by_text(kept)
    train_keys, val_keys = split_groups(groups, random.Random(SEED))
    train = to_rows(train_keys, groups, intent_map, "TR")
    val = to_rows(val_keys, groups, intent_map, "VA")

    oos = read_csv(OOS_VAL)
    for i, r in enumerate(oos, 1):
        val.append({"id": f"VO{i:05d}", "text": r["text"], "queue": "OUT_OF_SCOPE",
                    "intent": "oos", "source": "clinc150_oos_val"})

    SPLIT_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(TRAIN_SPLIT, train)
    write_csv(VAL_SPLIT, val)
    print(f"Wrote {TRAIN_SPLIT.name}: {len(train)} rows; {VAL_SPLIT.name}: {len(val)} rows "
          f"({len(val) - len(oos)} Banking77 + {len(oos)} out of scope); seed {SEED}, val fraction {VAL_FRACTION}")


if __name__ == "__main__":
    main()
