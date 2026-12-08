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

# Error sheet (requirement R5). Rule: the ERROR_SHEET_ROWS most confident validation misroutes,
# ties in a fixed random order from SEED. Written by src/error_sheet.py.
ERROR_SHEET = ROOT / "docs" / "ERROR_SHEET.csv"
ERROR_SHEET_ROWS = 30

# Fingerprint of the validation split (ids and texts), recorded when the split was frozen.
# `python src/predictions.py fingerprint` must print this value; if it does not, the split changed.
VAL_FINGERPRINT = "685edae969a218c38e8bab632e058bcb6444ef8100497356bb34dcfaf1fd8fa2"
