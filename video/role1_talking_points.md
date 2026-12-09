# Chapter 2 talking points: data, a fair split, the leak check and field sample A

Speaker: Rishabh Kothari, Data and Evaluation Owner. Target length: about 1 minute 45 seconds. Every number below is in a committed file; show that file on screen while you say it.

## 1. Where the data comes from (15 s)

- Show `docs/DATA_AUDIT.md`, section 1.
- "Banking77 for training, CLINC150 for out-of-scope and field sample A, both downloaded from the original repositories, because only the originals pass the bank's SHA-256 check and carry a licence we can cite."
- Run `python client/build_data.py` (or show its output): both built files match the client's copy.

## 2. A split nobody can game (30 s)

- Show `src/data.py` and `src/settings.py` (`SEED = 42`, `VAL_FRACTION = 0.15`).
- "31 texts repeat in Banking77 train. A plain random split would put copies on both sides and inflate validation. So I group by normalised text first, then stratify by intent: 8,508 training rows and 1,595 validation rows, including all 100 out-of-scope validation messages."
- "15% gives 119 fraud messages in validation, enough to see a single miss."

## 3. The leak check (20 s)

- Run on screen: `python client/accept.py leaks --train data/splits/train.csv --val data/splits/val.csv`
- "0 validation rows in training, 0 field A rows in training. 22 training texts also appear in the frozen test. We keep them, because dropping them would mean choosing training data by looking at the test, and we report them as a limitation: at most 0.7% of the test."
- Run `python src/predictions.py fingerprint`: "the validation split has not changed since Monday."

## 4. What counts as a fair test (25 s)

- Show `docs/DECISIONS.md`, DEC-006.
- "Validation is the only file we tune on. Field samples A and B are read once per saved model. The frozen test runs once per system tomorrow, at the freeze, and `results/test_runs.log` has zero runs today."

## 5. Field sample A (25 s)

- Show `results/val/baseline.json` and `results/field/a_baseline.json` side by side.
- "On validation the baseline passes all five terms: 72.5% auto-routed, 0.8% misroutes, Rs 3,521 per 1,000. On field A, 360 banking messages written by other people, the same model at the same threshold auto-routes only 21.7%, misroutes 3.8%, and costs Rs 15,289 per 1,000."
- "So the baseline is accurate when it is confident, but new wording makes it unsure much more often. That is the number the neural model and Thursday's change have to move."

## 6. One limitation (10 s)

- "The data has no Indian payment words: zero rows mention UPI, KYC, rupees or NEFT. Field sample B is how we test that gap."
