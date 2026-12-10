# Predict one file with all 3 saved systems, WITHOUT training anything
# Run from the repo root:
#
#   python src/predict_all.py --input data/frozen_test.csv --out results/final
#       -> results/final/keyword.csv, baseline.csv, neural.csv      (for the freeze)
#
#   python src/predict_all.py --input data/field_b.csv --out results/field --prefix b_
#       -> results/field/b_keyword.csv, b_baseline.csv, b_neural.csv (field sample B)
#
# Only the id and text columns of the input are read. The gold labels are never looked at:
# the numbers come from client/accept.py, never from here.
#
# Each system uses its saved model and its own operating point from src/settings.py:
#   keyword  : the bank's regex rules (client/keyword_rules.csv), first match wins
#   baseline : models/baseline_v1.joblib, threshold 0.70, fraud guard 0.20 (DEC-005)
#   neural   : models/neural_v1.pt,       threshold 0.90, fraud guard 0.20 (DEC-007)

import argparse
import json
import os
import re

import joblib
import pandas as pd
import torch
import torch.nn as nn

from settings import (BASELINE_MODEL, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD,
                      NEURAL_MODEL, NEURAL_VOCAB, NEURAL_THRESHOLD, NEURAL_FRAUD_GUARD)
from operating_point import intents_to_queues, decide
from keyword_router import load_rules, route


# ---------------------------------------------------------------
# 1. Which file to predict, and where to write
# ---------------------------------------------------------------
parser = argparse.ArgumentParser(description='Predict a file with the keyword router, baseline and neural model')
parser.add_argument('--input', required=True, help='CSV with id and text columns')
parser.add_argument('--out', required=True, help='folder for the prediction CSVs')
parser.add_argument('--prefix', default='', help="put before each file name, e.g. 'b_' for field sample B")
args = parser.parse_args()

df = pd.read_csv(args.input)
ids = df['id']
texts = df['text'].fillna('').astype(str)
print('Messages to predict:', len(df))
os.makedirs(args.out, exist_ok=True)


def save(name, queues, confidences):
    """Write id, queue, confidence: the format client/accept.py scores."""
    path = os.path.join(args.out, args.prefix + name + '.csv')
    pd.DataFrame({'id': ids, 'queue': queues, 'confidence': confidences}).to_csv(path, index=False)
    print(f'{name:9s} -> {path}   (sent to a person: {sum(q == "HUMAN" for q in queues)})')


# ---------------------------------------------------------------
# 2. Keyword router: the bank's 7 rules
# ---------------------------------------------------------------
rules = load_rules()
results = [route(t, rules) for t in texts]
save('keyword', [q for q, c in results], [c for q, c in results])


# ---------------------------------------------------------------
# 3. Baseline: TF-IDF + logistic regression (saved model, no training)
# ---------------------------------------------------------------
baseline = joblib.load(BASELINE_MODEL)
queue_probs = intents_to_queues(baseline.predict_proba(texts), baseline.classes_)

queues, confidences = [], []
for probs in queue_probs:
    queue, confidence = decide(probs, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD)
    queues.append(queue)
    confidences.append(round(float(confidence), 4))
save('baseline', queues, confidences)


# ---------------------------------------------------------------
# 4. Neural model: rebuild the same network, then load the saved weights
# ---------------------------------------------------------------
info = json.load(open(NEURAL_VOCAB))          # vocabulary, intent names, sizes
vocab, intents, max_len = info['vocab'], info['intents'], info['max_len']


def tokenize(text):
    # the same rule as src/neural.py
    return re.findall(r"[a-z0-9']+", str(text).lower())


def encode(texts):
    rows = []
    for text in texts:
        word_ids = [vocab.get(w, 1) for w in tokenize(text)][:max_len]   # 1 = unknown word
        rows.append(word_ids + [0] * (max_len - len(word_ids)))          # 0 = padding
    return torch.tensor(rows, dtype=torch.long)


class MeanEmbeddingModel(nn.Module):
    # the same network as src/neural.py
    def __init__(self, vocab_size, embed_dim, n_classes):
        super().__init__()
        self.embedding = nn.EmbeddingBag(vocab_size, embed_dim, mode='mean', padding_idx=0)
        self.linear = nn.Linear(embed_dim, n_classes)

    def forward(self, word_ids):
        return self.linear(self.embedding(word_ids))


neural = MeanEmbeddingModel(len(vocab), info['embed_dim'], len(intents))
neural.load_state_dict(torch.load(NEURAL_MODEL, map_location='cpu'))
neural.eval()

with torch.no_grad():
    intent_probs = torch.softmax(neural(encode(texts)), dim=1).numpy()

# 'out_of_scope' belongs to no queue: drop its column before adding intents into queues
keep = [i for i, name in enumerate(intents) if name != 'out_of_scope']
queue_probs = intents_to_queues(intent_probs[:, keep], [intents[i] for i in keep])

queues, confidences = [], []
for probs in queue_probs:
    queue, confidence = decide(probs, NEURAL_THRESHOLD, NEURAL_FRAUD_GUARD)
    queues.append(queue)
    confidences.append(round(float(confidence), 4))
save('neural', queues, confidences)


# ---------------------------------------------------------------
# 5. What to run next
# ---------------------------------------------------------------
print('\nScore each file with the bank\'s script, for example:')
if 'frozen' in args.input:
    for name in ['keyword', 'baseline', 'neural']:
        print(f'python client/accept.py test --pred {args.out}/{name}.csv --name {name}')
else:
    for name in ['keyword', 'baseline', 'neural']:
        p = f'{args.out}/{args.prefix}{name}'
        print(f'python client/accept.py score --gold {args.input} --pred {p}.csv --out {p}.json')