"""Every setting that changes a result lives here, so nothing is scattered through the code."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Data files
RAW_TRAIN = ROOT / "data" / "raw" / "banking77_train.csv"
OOS_VAL = ROOT / "data" / "oos_val.csv"
OOS_TRAIN = ROOT / "data" / "oos_train.csv"
FIELD_A = ROOT / "data" / "field_a.csv"
FIELD_B = ROOT / "data" / "field_b.csv"
FROZEN = ROOT / "data" / "frozen_test.csv"
INTENT_MAP = ROOT / "client" / "intent_to_queue.csv"
KEYWORD_RULES = ROOT / "client" / "keyword_rules.csv"
SPLIT_DIR = ROOT / "data" / "splits"
TRAIN_SPLIT = SPLIT_DIR / "train.csv"
VAL_SPLIT = SPLIT_DIR / "val.csv"

# The split (DEC-001). Changing either value changes every number downstream.
SEED = 42
VAL_FRACTION = 0.15

QUEUES = ["FRAUD", "CARDS", "CHARGES", "TRANSFERS", "TOPUPS", "ACCOUNT", "CASH"]
HUMAN = "HUMAN"
OOS = "OUT_OF_SCOPE"
