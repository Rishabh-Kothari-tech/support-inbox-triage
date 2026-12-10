# DEC-008 experiment: the same baseline, plus an "out_of_scope" class
# Run from the repo root:   python src/baseline_oos.py
#
# Why: the error sheet shows out-of-scope messages ("where do eggs come from")
# auto-routed to a bank queue. The baseline never saw a non-banking message,
# so it always picks one of the 77 banking intents.
#
# The ONE change: add the 100 out-of-scope TRAINING messages (data/oos_train.csv)
# as an extra class 'out_of_scope'. Everything else is as in baseline.py
# (same TF-IDF, same C=10, same threshold 0.70, same fraud guard 0.20).
#
# The probability of 'out_of_scope' belongs to no queue, so it is left out when
# we add intents into queues. A message that looks out of scope therefore has
# a low top-queue probability and goes to a person.

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from settings import (TRAIN_SPLIT, VAL_SPLIT, FIELD_A, OOS_TRAIN, SEED, OOS, QUEUES,
                      BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD)
from operating_point import intents_to_queues, decide

MODEL_PATH = 'models/baseline_v2_oos.joblib'


# ---------------------------------------------------------------
# 1. Load the training data, and add the out-of-scope messages
# ---------------------------------------------------------------
train = pd.read_csv(TRAIN_SPLIT)
train = train[train['queue'] != OOS]
print('Banking training rows:', len(train))

oos = pd.read_csv(OOS_TRAIN)
oos['intent'] = 'out_of_scope'
train = pd.concat([train[['text', 'intent']], oos[['text', 'intent']]])
print('Training rows with out-of-scope added:', len(train))
print('Number of classes:', train['intent'].nunique())   # 77 intents + out_of_scope


# ---------------------------------------------------------------
# 2. Same model as baseline.py
# ---------------------------------------------------------------
model = Pipeline([
    ('tfidf', TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
    ('logreg', LogisticRegression(C=10, max_iter=2000, random_state=SEED)),
])
model.fit(train['text'], train['intent'])
print('Model trained.')

os.makedirs('models', exist_ok=True)
joblib.dump(model, MODEL_PATH)
print('Saved model to', MODEL_PATH)


# ---------------------------------------------------------------
# 3. Predict a file (same outputs as baseline.py)
# ---------------------------------------------------------------
def predict_file(input_path, output_path):
    df = pd.read_csv(input_path)
    texts = df['text'].fillna('').astype(str)

    intent_probs = model.predict_proba(texts)          # 78 columns

    # Drop the 'out_of_scope' column: it belongs to no queue
    names = list(model.classes_)
    keep = [i for i, name in enumerate(names) if name != 'out_of_scope']
    intent_probs = intent_probs[:, keep]
    names = [names[i] for i in keep]

    queue_probs = intents_to_queues(intent_probs, names)   # 7 columns

    queues, confidences = [], []
    for probs in queue_probs:
        queue, confidence = decide(probs, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD)
        queues.append(queue)
        confidences.append(round(confidence, 4))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pd.DataFrame({'id': df['id'], 'queue': queues, 'confidence': confidences}).to_csv(output_path, index=False)

    probs_df = pd.DataFrame(queue_probs.round(6), columns=QUEUES)
    probs_df.insert(0, 'id', df['id'])
    probs_df.to_csv(output_path.replace('.csv', '_probs.csv'), index=False)
    print(f'Predicted {len(df)} messages -> {output_path}')


predict_file(VAL_SPLIT, 'results/val/baseline_oos.csv')
predict_file(FIELD_A, 'results/field/a_baseline_oos.csv')

print('\nScore it with the bank\'s script:')
print('python client/accept.py score --gold data/splits/val.csv --pred results/val/baseline_oos.csv --out results/val/baseline_oos.json')
print('python client/accept.py score --gold data/field_a.csv --pred results/field/a_baseline_oos.csv --out results/field/a_baseline_oos.json')