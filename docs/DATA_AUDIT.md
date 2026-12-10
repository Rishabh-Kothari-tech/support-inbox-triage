# Data audit

Owner: Rishabh Kothari. Due at the Stage 1 gate, Mon 7 Dec, 23:59 IST.

Every number below was printed by `python src/audit.py` or `python client/accept.py leaks`, run on the split built by `python src/data.py` (seed 42). Questions not yet answered are marked **open** with a date.

## 1. Sources and licences

| Source | Link you downloaded from | Licence | Rows you received | What the licence lets you do | How you will cite it |
|---|---|---|---|---|---|
| Banking77 train | https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/master/banking_data/train.csv | CC BY 4.0 | 10,003 | Use, share and adapt, including commercially, with attribution | Casanueva et al. (2020), arXiv 2003.04807, in the README and the presentation |
| Banking77 test | https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/master/banking_data/test.csv | CC BY 4.0 | 3,080 | As above | As above |
| CLINC150 | https://raw.githubusercontent.com/clinc/oos-eval/master/data/data_full.json | CC BY 3.0 | data_full.json: 100 OOS train, 100 OOS val, 1,000 OOS test (300 used in the frozen test), plus 12 banking intents for field sample A (360 rows) | Use, share and adapt with attribution | Larson et al. (2019), EMNLP, in the README and the presentation |

- `client/build_data.py` printed "matches the client's copy" for both `frozen_test.csv` (3,380 rows) and `field_a.csv` (360 rows).
- The source matters because Kaggle mirrors carry "Unknown" licences and may differ byte for byte. The bank's SHA-256 check only passes on the original files, and only the originals give us a licence we can cite.

## 2. Counts and balance

- Training messages per intent: from 35 to 187, median 127.
  - Smallest five: contactless_not_working 35, virtual_card_not_working 41, card_acceptance 59, card_swallowed 61, lost_or_stolen_card 82.
  - Largest five: card_payment_fee_charged 187, direct_debit_payment_not_recognised 182, balance_not_updated_after_cheque_or_cash_deposit 181, wrong_amount_of_cash_received 180, cash_withdrawal_charge 177.
- Queue mix, Banking77 train vs frozen test:

| Queue | Intents | Train | Train % | Frozen test | Frozen % |
|---|---|---|---|---|---|
| FRAUD | 6 | 799 | 8.0% | 240 | 7.1% |
| CARDS | 21 | 2,390 | 23.9% | 840 | 24.9% |
| CHARGES | 17 | 2,560 | 25.6% | 680 | 20.1% |
| TRANSFERS | 10 | 1,409 | 14.1% | 400 | 11.8% |
| TOPUPS | 9 | 1,188 | 11.9% | 360 | 10.7% |
| ACCOUNT | 9 | 1,013 | 10.1% | 360 | 10.7% |
| CASH | 5 | 644 | 6.4% | 200 | 5.9% |
| OUT_OF_SCOPE | 0 | 0 | 0.0% | 300 | 8.9% |

- They differ because the test file has exactly 40 messages per intent, so a queue's test share follows its number of intents, while the train share follows how many messages each intent happened to get. The frozen test also holds 300 out-of-scope messages that Banking77 train has none of.
- The smallest queue is CASH (644), and FRAUD is next (799). One of the six FRAUD intents, lost_or_stolen_card, is among the five smallest intents (82). A model tends to under-predict small classes, so FRAUD recall is the number to watch, and the fraud term allows only 4 misses in 240.

## 3. Message length

- Words per message (Banking77 train): shortest 2, median 10, 95th percentile 29, longest 79.
- Shortest: "Cancel Transaction", "passcode retrieval", "Lost password", "pending transaction?", "Transfer declined.". These are too short for confident routing, and a system should be allowed to send them to HUMAN.
- Longest: four of the five are near-copies of a bank reply about verification timing ("You will hear back from us about your verification results in 10 minutes...", unable_to_verify_identity). They read like agent text, not customer text. The fifth is a student abroad asking about a transfer fee.
- An empty message has no words, so it goes to HUMAN by rule (guardrail, requirement R7).
- The same statistics on every file we score (words per message, split on spaces):

| File | Rows | Shortest | Median | 95th percentile | Longest |
|---|---|---|---|---|---|
| `data/splits/train.csv` | 8,508 | 2 | 10 | 30 | 78 |
| `data/splits/val.csv` | 1,595 | 1 | 9 | 27 | 79 |
| `data/field_a.csv` | 360 | 3 | 10 | 16 | 23 |
| `data/frozen_test.csv` | 3,380 | 2 | 9 | 23 | 69 |

- Field sample A has the same median length as training but a much shorter tail (longest 23 words against 78), so its difficulty comes from different wording, not from length.

## 4. Repeats and conflicts

- Normalisation rule, the same as `client/accept.py`: lower case, every character other than a to z, 0 to 9 and space becomes a space, runs of spaces collapse to one, trim.
- After normalising, 31 rows of Banking77 train repeat an earlier text. Of these, 29 sit inside our training split (the leak check reports 29) and the rest inside validation.
- One text carries two intents: "has my top up gone through" is labelled pending_top_up and top_up_reverted. Both map to TOPUPS, so the conflict does not change the queue.
- Decision (DEC-001): keep repeats, but keep every copy of a text on the same side of the split so that no validation text appears in training. Keep the single conflict, because both labels give the same queue.

## 5. Overlaps between sets

```
Leak check: 8508 training rows, 1595 validation rows (text compared after lower-casing and removing punctuation)
Validation rows whose text also appears in training: 0   PASS
Rows of field_a.csv that appear in training: 0   PASS
Repeated texts inside training: 29   (for your data audit)
Training texts that also appear in the frozen test: 22   (decide what to do, and record it)
Leak check passed
```

- How the split was built (`src/data.py`): group Banking77 train by normalised text, then for each intent shuffle its groups with `random.Random(42)` and put 15% of them into validation. Then add the 100 messages of `data/oos_val.csv`. Result: train 8,508, validation 1,595 (1,495 Banking77 plus 100 out of scope). Any training text found in a field sample is dropped (0 today; this re-runs when `data/field_b.csv` exists).
- Validation queue mix (1,595 rows): CHARGES 384, CARDS 357, TRANSFERS 212, TOPUPS 176, ACCOUNT 151, FRAUD 119, CASH 96, OUT_OF_SCOPE 100. All 77 intents appear in validation, the smallest with 5 rows. Every train and validation row carries the queue from `client/intent_to_queue.csv` (0 mismatches), ids are unique within and across the two files, and the 100 rows of `data/oos_val.csv` are all in validation as `VO00001` to `VO00100`.
- Every pair of files, after the same normalisation (texts in common):

| | train | val | field A | frozen test | oos_train |
|---|---|---|---|---|---|
| val | 0 | | | | |
| field A | 0 | 0 | | | |
| frozen test | 22 | 4 | 1 | | |
| oos_val | 0 | 100 (by design) | 0 | 0 | 0 |

- 4 validation texts and 1 field A text also appear in the frozen test. They are Banking77 or CLINC150 messages that the public datasets repeat; we leave them, because validation and field A are only read, never trained on, and changing them would mean choosing data by looking at the test.
- 22 training texts also appear in the frozen test, for example "Where can I use my card?" and "What businesses accept this card?". Decision (DEC-002): keep them in training, because they are in the public Banking77 train file the bank pointed us to. Report the overlap in the README's known limitations, since it can inflate the frozen-test score by at most 22 of 3,380 messages (0.7%).

## 6. A 50-message read for label quality

- Sample: `data/audit_sample_50.csv`, 50 training rows drawn with `random.Random(7)` by `src/audit.py`, with columns `member_1`, `member_2` and `note`.
- Each reviewer marked every row agree or disagree with its gold queue against `client/queues.md`, without seeing the other's marks: Rishabh Kothari (`member_1`, PR #17) and Chetan Verma (`member_2`, PR #21).
- **Result** (counted from the two columns of `data/audit_sample_50.csv`): Rishabh agrees with all 50 gold labels. Chetan agrees with 46 and disagrees with 4 (8%). The two reviewers give the same mark on 46 of 50 rows (92%). No row is disputed by both reviewers, so we found no label that is clearly wrong.
- The 4 rows Chetan disputes, with their gold intent and queue:
  - TR02472 "Can you tell me what this cash withdrawal is?": `cash_withdrawal_not_recognised`, FRAUD. It reads as a plain question, but the intent is an unrecognised withdrawal, which the client's map sends to FRAUD.
  - TR05992 "The card payment didn't work": `reverted_card_payment?`, CHARGES. It could equally be a CARDS problem.
  - TR00951 "cash and check deposit has not gone thru": `balance_not_updated_after_cheque_or_cash_deposit`, TOPUPS. A cash deposit can read as CASH.
  - TR07105, a long message about unexpected fees while studying abroad: `transfer_fee_charged`, CHARGES. The message never says it was a transfer.
- **Where they cluster:** 2 in CHARGES, 1 in FRAUD, 1 in TOPUPS. Each is a message that fits two queues, the same pattern as the two_queues and map_disagreement tags on the error sheet (DEC-008), not a typo in the labels.
- **What it means:** on this sample the Banking77 labels look reliable (0 of 50 disputed by both reviewers), but a few messages are honestly ambiguous between queues. A model is likely to lose a small share of misroutes on such messages whatever it does; a map change for them is the client's call.
- Background: Ying and Thomas (2022) report label errors in BANKING77. With only 50 rows we cannot measure the error rate precisely; one disputed row is 2% of the sample.
- If some share of labels is wrong, no model can honestly beat 100% minus that share on the official labels. That makes a single vendor accuracy figure (the client's 93% claim) hard to read without knowing how it was measured.

## 7. What the data lacks for an Indian bank

- Indian payment words in Banking77 train (rows containing the word): upi 0, rupee/rupees 0, rs 0, inr 0, kyc 0, aadhaar 0, pan 0, neft 0, imps 0, rtgs 0, ifsc 0, otp 0, paytm 0, gpay 0, phonepe 0.
- The data is UK and Europe flavoured: gbp 66, uk 61, pound 43, pounds 25, euros 4, euro 2.
- Also missing: Hinglish and other code-mixed text, regional spellings, and requests about UPI disputes or KYC re-verification.
- Field sample B tests this gap. Writers are asked to use Indian context (UPI, rupees, KYC, Hinglish). A worrying result would be a share of field B messages auto-routed to the wrong queue clearly above our validation misroute rate, or any FRAUD message in field B auto-routed to a non-fraud queue.

## 8. Field sample A: what it adds to a fair test

- 360 CLINC150 messages from 12 banking and card intents, 30 each, mapped to five of the seven queues by `client/field_a_map.csv`: CARDS 180, FRAUD 90, ACCOUNT 30, CHARGES 30, TRANSFERS 30. TOPUPS, CASH and out-of-scope do not appear, so the out-of-scope term is not applicable on this file.
- The messages were written by different people for a different dataset, so field A measures how the system copes with wording it never saw. It is never used for training or for choosing a threshold; `python src/evaluate_field_a.py` only reads it.
- Baseline at its validation operating point (`results/field/a_baseline.json`, written by `accept.py score`): auto-routed 78 of 360 (21.7%, validation 72.5%), misroutes 3 of 78 (3.8%, validation 0.8%), fraud sent to a wrong queue 1 of 90, cost Rs 15,289 per 1,000 (validation Rs 3,521). The full comparison and what it means is DEC-006 in `docs/DECISIONS.md`.

## 9. Decisions taken from this audit

| Decision | Entry in `docs/DECISIONS.md` | Owner |
|---|---|---|
| Split: group repeats, stratify by intent, 15% validation, seed 42, plus 100 OOS in validation | DEC-001 | Rishabh Kothari |
| Keep the 22 train texts that also appear in the frozen test, and report them | DEC-002 | Rishabh Kothari |
| A fair test is three files read with one scorer: validation to tune, field A and B to check, the frozen test once | DEC-006 | Rishabh Kothari |
