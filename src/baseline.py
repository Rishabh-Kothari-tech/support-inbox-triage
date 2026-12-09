# Baseline: TF-IDF + Logistic Regression
# Run from the repo root:   python src/baseline.py
#
# What it does:
#   1. trains on data/splits/train.csv
#   2. saves the model to models/baseline_v1.joblib
#   3. predicts validation and field sample A, and saves the predictions

import os
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from settings import (TRAIN_SPLIT, VAL_SPLIT, FIELD_A, SEED, OOS, QUEUES,
                      BASELINE_MODEL, BASELINE_THRESHOLD, BASELINE_FRAUD_GUARD)
from operating_point import intents_to_queues, decide


# ---------------------------------------------------------------
# 1. Load the training data
# ---------------------------------------------------------------
train = pd.read_csv(TRAIN_SPLIT)
print('Training rows:', len(train))

# Out-of-scope messages have no intent, so we do not train on them.
# The threshold (not a class) decides what goes to a person.
train = train[train['queue'] != OOS]
print('Training rows after removing out-of-scope:', len(train))
print('Number of intents:', train['intent'].nunique())


# ---------------------------------------------------------------
# 2. Build the model: TF-IDF -> Logistic Regression
# ---------------------------------------------------------------
# TF-IDF turns each message into numbers.
#   ngram_range=(1, 2): use single words AND word pairs ("not recognised")
#   sublinear_tf=True : a word repeated 5 times does not count 5x
# Logistic regression then scores each of the 77 intents.
model = Pipeline([
    ('tfidf', TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
    ('logreg', LogisticRegression(C=10, max_iter=2000, random_state=SEED)),
])

model.fit(train['text'], train['intent'])
print('Model trained.')


# ---------------------------------------------------------------
# 3. Save the model, so predict.py can use it without retraining
# ---------------------------------------------------------------
os.makedirs(os.path.dirname(BASELINE_MODEL), exist_ok=True)
joblib.dump(model, BASELINE_MODEL)
print('Saved model to', BASELINE_MODEL)


# ---------------------------------------------------------------
# 4. Predict a file and save two CSVs:
#      <name>.csv        -> id, queue, confidence   (what accept.py scores)
#      <name>_probs.csv  -> id + the 7 queue probabilities (for the chart)
# ---------------------------------------------------------------
def predict_file(input_path, output_path):
    df = pd.read_csv(input_path)
    texts = df['text'].fillna('').astype(str)

    intent_probs = model.predict_proba(texts)                     # 77 columns
    queue_probs = intents_to_queues(intent_probs, model.classes_)  # 7 columns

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


predict_file(VAL_SPLIT, 'results/val/baseline.csv')

if os.path.exists(FIELD_A):
    predict_file(FIELD_A, 'results/field/a_baseline.csv')

print('\nNow score it with the bank\'s script:')
print('python client/accept.py score --gold data/splits/val.csv --pred results/val/baseline.csv --out results/val/baseline.json')