# Threshold trade-off chart (requirement R4, demo step D5)
# Run from the repo root:
#     python src/chart.py            -> for the baseline
#     python src/chart.py neural     -> for Chetan's neural model
#
# For every threshold from 0.30 to 0.99 we apply the decision rule and count
# the bank's five terms on validation. Then we draw them.
# (The numbers we REPORT always come from client/accept.py. This chart is
#  only for CHOOSING the threshold.)

import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')      # draw to a file, no screen needed
import matplotlib.pyplot as plt

import settings
from settings import VAL_SPLIT, QUEUES, HUMAN, OOS
from operating_point import decide


# ---------------------------------------------------------------
# 1. Which model? Read its settings, e.g. BASELINE_THRESHOLD
# ---------------------------------------------------------------
name = sys.argv[1] if len(sys.argv) > 1 else 'baseline'
chosen_threshold = getattr(settings, name.upper() + '_THRESHOLD')
fraud_guard = getattr(settings, name.upper() + '_FRAUD_GUARD')
print(f'Model: {name}, chosen threshold: {chosen_threshold}, fraud guard: {fraud_guard}')


# ---------------------------------------------------------------
# 2. Load the true queues and the model's 7 queue probabilities
# ---------------------------------------------------------------
gold = pd.read_csv(VAL_SPLIT)[['id', 'queue']]
probs = pd.read_csv(f'results/val/{name}_probs.csv')
data = gold.merge(probs, on='id')          # one row per validation message

true_queue = data['queue'].values
prob_matrix = data[QUEUES].values
n = len(data)
n_fraud = (true_queue == 'FRAUD').sum()
n_oos = (true_queue == OOS).sum()


# ---------------------------------------------------------------
# 3. Try every threshold and count the bank's terms
# ---------------------------------------------------------------
rows = []
for threshold in np.arange(0.30, 1.00, 0.01):
    predicted = [decide(p, threshold, fraud_guard)[0] for p in prob_matrix]
    predicted = np.array(predicted)

    auto = predicted != HUMAN                              # auto-routed messages
    misroutes = (auto & (predicted != true_queue)).sum()
    fraud_missed = ((true_queue == 'FRAUD') & auto & (predicted != 'FRAUD')).sum()
    oos_auto = ((true_queue == OOS) & auto).sum()
    humans = (~auto).sum()
    cost = (40 * misroutes + 12 * humans + 2000 * fraud_missed) / n * 1000

    rows.append({
        'threshold': round(threshold, 2),
        'auto_share': auto.sum() / n,
        'misroute_rate': misroutes / auto.sum() if auto.sum() > 0 else 0,
        'fraud_missed': fraud_missed,
        'oos_auto': oos_auto,
        'cost_per_1000': round(cost),
    })

sweep = pd.DataFrame(rows)
sweep.to_csv(f'results/val/{name}_sweep.csv', index=False)


# ---------------------------------------------------------------
# 4. Which thresholds pass ALL five terms? (limits scaled to validation size)
# ---------------------------------------------------------------
sweep['passes_all'] = ((sweep['auto_share'] >= 0.70) &
                       (sweep['misroute_rate'] <= 0.03) &
                       (sweep['fraud_missed'] <= int(n_fraud * 4 / 240)) &
                       (sweep['oos_auto'] <= int(n_oos * 0.10)) &
                       (sweep['cost_per_1000'] < 12000))

print(f'\nValidation: {n} messages, {n_fraud} fraud, {n_oos} out of scope')
print('Every 0.05 step (use these numbers in the decision log):\n')
print(sweep[sweep['threshold'].round(2).isin(np.round(np.arange(0.30, 1.00, 0.05), 2))].to_string(index=False))

passing = sweep[sweep['passes_all']]
if len(passing) > 0:
    print(f'\nThresholds passing every term: {passing.threshold.min()} to {passing.threshold.max()}')
else:
    print('\nNo threshold passes every term. Look at the table to see which term fails.')


# ---------------------------------------------------------------
# 5. Draw the chart: 4 panels, red dashed line = the bank's limit
# ---------------------------------------------------------------
fig, ax = plt.subplots(2, 2, figsize=(11, 7))

ax[0, 0].plot(sweep['threshold'], sweep['auto_share'])
ax[0, 0].axhline(0.70, color='red', linestyle='--', label='at least 70%')
ax[0, 0].set_title('Share auto-routed')

ax[0, 1].plot(sweep['threshold'], sweep['misroute_rate'])
ax[0, 1].axhline(0.03, color='red', linestyle='--', label='at most 3%')
ax[0, 1].set_title('Misroutes among auto-routed')

ax[1, 0].plot(sweep['threshold'], sweep['fraud_missed'])
ax[1, 0].set_title('Fraud messages auto-routed to a wrong queue')

ax[1, 1].plot(sweep['threshold'], sweep['cost_per_1000'])
ax[1, 1].axhline(12000, color='red', linestyle='--', label='below Rs 12,000')
ax[1, 1].set_title('Cost per 1,000 messages (Rs)')

for a in ax.flat:
    a.axvline(chosen_threshold, color='gray', linestyle=':')   # our chosen threshold
    a.set_xlabel('Threshold')
    a.grid(alpha=0.3)
    if a.get_legend_handles_labels()[0]:
        a.legend()

plt.suptitle(f'{name}: threshold trade-off on validation (dotted line = chosen {chosen_threshold})')
plt.tight_layout()
plt.savefig(f'results/{name}_tradeoff.png', dpi=120)
print(f'\nSaved results/{name}_tradeoff.png')