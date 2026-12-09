# Neural model: mean of word embeddings -> linear layer (PyTorch)
# Run from the repo root:   python src/neural.py
#
# What it does:
#   1. turns every message into a list of word ids (a vocabulary built from TRAIN only)
#   2. trains  EmbeddingBag(mean) -> Linear  on the 77 intents (+ out_of_scope, see settings)
#   3. logs train and validation loss every epoch, stops early (patience rule)
#   4. saves the best model, its vocabulary and the loss curve
#   5. predicts validation and field sample A, and saves the predictions
#
# STOPPING RULE (written before training):
#   keep the weights from the epoch with the LOWEST validation loss;
#   stop when validation loss has not improved for PATIENCE epochs in a row.

import os
import re
import json
import random
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from settings import (TRAIN_SPLIT, VAL_SPLIT, FIELD_A, OOS_TRAIN, SEED, OOS, QUEUES,
                      NEURAL_MODEL, NEURAL_VOCAB, NEURAL_THRESHOLD, NEURAL_FRAUD_GUARD,
                      NEURAL_EMBED_DIM, NEURAL_MAX_LEN, NEURAL_BATCH, NEURAL_LR,
                      NEURAL_MAX_EPOCHS, NEURAL_PATIENCE, NEURAL_USE_OOS_TRAIN)
from operating_point import intents_to_queues, decide


# ---------------------------------------------------------------
# 0. Fix every random seed, so the same command gives the same model
# ---------------------------------------------------------------
random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)


# ---------------------------------------------------------------
# 1. Load the data
# ---------------------------------------------------------------
train = pd.read_csv(TRAIN_SPLIT)
val = pd.read_csv(VAL_SPLIT)

# Out-of-scope messages have no Banking77 intent. Two options (a decision for the log):
#   NEURAL_USE_OOS_TRAIN = False -> train on the 77 intents only
#   NEURAL_USE_OOS_TRAIN = True  -> add the 100 out-of-scope TRAINING messages as an extra
#                                   class 'out_of_scope'. Its probability belongs to no queue,
#                                   so a message that looks off-topic gets a low queue
#                                   probability and goes to a person.
train = train[train['queue'] != OOS]
val = val.copy()
if NEURAL_USE_OOS_TRAIN:
    oos = pd.read_csv(OOS_TRAIN)
    oos['intent'] = 'out_of_scope'
    train = pd.concat([train, oos[['text', 'queue', 'intent']]])
    val.loc[val['queue'] == OOS, 'intent'] = 'out_of_scope'
    val_for_loss = val
else:
    val_for_loss = val[val['queue'] != OOS]

train = train.reset_index(drop=True)
val_for_loss = val_for_loss.reset_index(drop=True)
print('Train messages:', len(train), '| validation messages used for the loss:', len(val_for_loss))


# ---------------------------------------------------------------
# 2. Words -> ids
# ---------------------------------------------------------------
def tokenize(text):
    """'I can't find my card!' -> ['i', "can't", 'find', 'my', 'card']"""
    return re.findall(r"[a-z0-9']+", str(text).lower())

# Vocabulary from TRAIN only (using validation words would be a leak).
# id 0 = <pad> (filler for short messages), id 1 = <unk> (a word we never saw)
vocab = {'<pad>': 0, '<unk>': 1}
for text in train['text']:
    for word in tokenize(text):
        if word not in vocab:
            vocab[word] = len(vocab)
print('Vocabulary size:', len(vocab))

# The intents (77, or 78 with 'out_of_scope'), in alphabetical order -> class ids
intents = sorted(train['intent'].unique())
intent_to_id = {name: i for i, name in enumerate(intents)}


def encode(texts):
    """List of messages -> tensor of word ids, padded/cut to NEURAL_MAX_LEN."""
    rows = []
    for text in texts:
        ids = [vocab.get(w, 1) for w in tokenize(text)][:NEURAL_MAX_LEN]
        ids = ids + [0] * (NEURAL_MAX_LEN - len(ids))     # pad with 0
        rows.append(ids)
    return torch.tensor(rows, dtype=torch.long)


X_train = encode(train['text'])
y_train = torch.tensor([intent_to_id[i] for i in train['intent']])
X_val = encode(val_for_loss['text'])
y_val = torch.tensor([intent_to_id[i] for i in val_for_loss['intent']])


# ---------------------------------------------------------------
# 3. The model: average the word vectors, then one linear layer
# ---------------------------------------------------------------
class MeanEmbeddingModel(nn.Module):
    def __init__(self, vocab_size, embed_dim, n_classes):
        super().__init__()
        # One learned vector per word. padding_idx=0: the filler is ignored in the mean.
        self.embedding = nn.EmbeddingBag(vocab_size, embed_dim, mode='mean', padding_idx=0)
        self.linear = nn.Linear(embed_dim, n_classes)

    def forward(self, word_ids):
        message_vector = self.embedding(word_ids)    # (batch, embed_dim)
        return self.linear(message_vector)           # (batch, 77) scores


model = MeanEmbeddingModel(len(vocab), NEURAL_EMBED_DIM, len(intents))
loss_fn = nn.CrossEntropyLoss()        # softmax + log loss in one step
optimizer = torch.optim.Adam(model.parameters(), lr=NEURAL_LR)


# ---------------------------------------------------------------
# 4. Training loop: forward -> loss -> backward -> step
# ---------------------------------------------------------------
best_val_loss = float('inf')
best_epoch = 0
epochs_without_improvement = 0
history = []

for epoch in range(1, NEURAL_MAX_EPOCHS + 1):
    # --- train one epoch, in shuffled mini-batches ---
    model.train()
    order = torch.randperm(len(X_train))
    total_loss = 0.0
    for start in range(0, len(X_train), NEURAL_BATCH):
        batch = order[start:start + NEURAL_BATCH]
        optimizer.zero_grad()
        loss = loss_fn(model(X_train[batch]), y_train[batch])
        loss.backward()
        optimizer.step()
        total_loss += loss.item() * len(batch)
    train_loss = total_loss / len(X_train)

    # --- validation loss (no learning here) ---
    model.eval()
    with torch.no_grad():
        val_loss = loss_fn(model(X_val), y_val).item()
        val_acc = (model(X_val).argmax(dim=1) == y_val).float().mean().item()

    history.append({'epoch': epoch, 'train_loss': round(train_loss, 4),
                    'val_loss': round(val_loss, 4), 'val_intent_accuracy': round(val_acc, 4)})
    print(f'Epoch {epoch:2d} | train loss {train_loss:.4f} | val loss {val_loss:.4f} | val intent acc {val_acc:.3f}')

    # --- stopping rule ---
    if val_loss < best_val_loss:
        best_val_loss = val_loss
        best_epoch = epoch
        epochs_without_improvement = 0
        best_weights = {k: v.clone() for k, v in model.state_dict().items()}
    else:
        epochs_without_improvement += 1
        if epochs_without_improvement >= NEURAL_PATIENCE:
            print(f'Stopping: no improvement for {NEURAL_PATIENCE} epochs.')
            break

print(f'Best epoch: {best_epoch} (val loss {best_val_loss:.4f})')
model.load_state_dict(best_weights)


# ---------------------------------------------------------------
# 5. Save the loss log, the loss curve, the model and its vocabulary
# ---------------------------------------------------------------
os.makedirs('results', exist_ok=True)
log = pd.DataFrame(history)
log.to_csv('results/neural_loss.csv', index=False)

plt.figure(figsize=(7, 4))
plt.plot(log['epoch'], log['train_loss'], label='train loss')
plt.plot(log['epoch'], log['val_loss'], '--', label='validation loss')
plt.axvline(best_epoch, color='gray', linestyle=':', label=f'best epoch ({best_epoch})')
plt.xlabel('Epoch')
plt.ylabel('Cross-entropy loss')
plt.title('Neural model: loss per epoch')
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('results/neural_loss.png', dpi=120)
print('Saved results/neural_loss.csv and results/neural_loss.png')

os.makedirs(os.path.dirname(NEURAL_MODEL), exist_ok=True)
torch.save(model.state_dict(), NEURAL_MODEL)
with open(NEURAL_VOCAB, 'w') as f:
    json.dump({'vocab': vocab, 'intents': intents, 'embed_dim': NEURAL_EMBED_DIM,
               'max_len': NEURAL_MAX_LEN, 'best_epoch': best_epoch}, f)
print('Saved', NEURAL_MODEL, 'and', NEURAL_VOCAB)


# ---------------------------------------------------------------
# 6. Predict a file and save two CSVs (same format as the baseline):
#      <name>.csv        -> id, queue, confidence   (what accept.py scores)
#      <name>_probs.csv  -> id + the 7 queue probabilities (for the chart)
# ---------------------------------------------------------------
def predict_file(input_path, output_path):
    df = pd.read_csv(input_path)
    with torch.no_grad():
        scores = model(encode(df['text'].fillna('')))
        intent_probs = torch.softmax(scores, dim=1).numpy()     # one column per class

    # The 'out_of_scope' class belongs to no queue: drop its column before summing,
    # so its probability simply lowers every queue's probability.
    keep = [i for i, name in enumerate(intents) if name != 'out_of_scope']
    queue_probs = intents_to_queues(intent_probs[:, keep], [intents[i] for i in keep])  # 7 columns

    queues, confidences = [], []
    for probs in queue_probs:
        queue, confidence = decide(probs, NEURAL_THRESHOLD, NEURAL_FRAUD_GUARD)
        queues.append(queue)
        confidences.append(round(float(confidence), 4))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pd.DataFrame({'id': df['id'], 'queue': queues, 'confidence': confidences}).to_csv(output_path, index=False)

    probs_df = pd.DataFrame(queue_probs.round(6), columns=QUEUES)
    probs_df.insert(0, 'id', df['id'])
    probs_df.to_csv(output_path.replace('.csv', '_probs.csv'), index=False)
    print(f'Predicted {len(df)} messages -> {output_path}')


predict_file(str(VAL_SPLIT), 'results/val/neural.csv')
if os.path.exists(FIELD_A):
    predict_file(str(FIELD_A), 'results/field/a_neural.csv')

print('\nNow score it with the bank\'s script:')
print('python client/accept.py score --gold data/splits/val.csv --pred results/val/neural.csv --out results/val/neural.json')
