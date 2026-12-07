# Decision log

Write each decision on the day you take it, with the numbers that decided it. Each entry follows PROVE, the framework to do from the brief (our construction): which split the numbers came from, what the reference was, the one change, where it was verified, and what you decided. An entry without numbers is an opinion, and the strict PM will say so.

Rules:

1. One entry per decision, numbered DEC-001, DEC-002 and so on. Never edit an old entry; new evidence opens a new entry that refers back to it.
2. Every number names the file the client's scorer wrote it to.
3. The owner writes the entry and a teammate reviews it in the same pull request.
4. List at least three alternatives for the operating point decision, each with its number (requirement R4).

## Index

| ID | Date | Decision in one line | Owner | Reviewed by |
|---|---|---|---|---|
| DEC-000 | Example | Cap message length at 64 tokens | Example | Example |
| DEC-001 | Mon 7 Dec | Split: group repeats, stratify by intent, 15% validation, seed 42, plus 100 OOS in validation | <Data and Evaluation Owner> | <teammate> |
| DEC-002 | Mon 7 Dec | Keep the 22 training texts that also appear in the frozen test, and report them | <Data and Evaluation Owner> | <teammate> |
| DEC-003 | Mon 7 Dec | Keyword router is reference 1: it fails three of five terms on validation | <Baseline and Operating-Point Owner> | <teammate> |

## Entry format

### DEC-000 Cap message length at 64 tokens (EXAMPLE: the decision and its numbers are invented and unrelated to your client terms)

- **Date and owner:** <day>, <name>. **Reviewed by:** <name>, in pull request <#n>.
- **P, Partition:** numbers from validation split v1, `data/splits/val.csv`, unchanged since commit <hash>.
- **R, Reference first:** no cap: 2.4 seconds per epoch, validation loss 0.61 (`results/val/nocap.json`).
- **O, One change:** cap at 64 tokens: 1.6 seconds per epoch, validation loss 0.61 (`results/val/cap64.json`).
- **V, Verified where we did not tune:** field sample A: no change in the share of messages auto-routed.
- **Alternatives eliminated:** cap at 16 tokens (validation loss 0.70, cuts the end off 9% of messages); cap at 128 tokens (2.3 seconds per epoch, no gain over 64).
- **E, Explain and record:** cap at 64 tokens. It saves a third of the training time and loses nothing we can measure. We revisit it if the bank's own messages turn out longer than the training data.
- **What would change this decision:** <the result that would reopen it>.

### DEC-001 Fixed split of Banking77 train

- **Date and owner:** Mon 7 Dec, <Data and Evaluation Owner>. **Reviewed by:** <name>, in pull request <#n>.
- **P, Partition:** `python src/data.py` writes `data/splits/train.csv` (8,508 rows) and `data/splits/val.csv` (1,595 rows: 1,495 Banking77 and 100 out of scope). Settings are in `src/settings.py`: `SEED = 42`, `VAL_FRACTION = 0.15`.
- **R, Reference first:** a plain random 85/15 row split would let the 31 repeated texts sit on both sides. `accept.py leaks` would then report validation rows that also appear in training.
- **O, One change:** group rows by normalised text (the rule in `client/accept.py`) before splitting, and stratify by intent so each intent keeps about 15% of its texts in validation.
- **V, Verified:** `accept.py leaks` reports 0 validation rows in training and 0 field sample A rows in training. Leak check passed.
- **Alternatives eliminated:** (a) 10% validation gives about 1,000 Banking77 rows, about 80 fraud messages. One fraud miss would then move the fraud rate by about 1.25 points, too coarse for a 4-in-240 term. (b) 20% validation leaves about 8,000 training rows, and the smallest intent (35 rows) would train on about 28. (c) Splitting by queue instead of intent could leave a small intent such as contactless_not_working with almost no validation rows.
- **E, Explain and record:** 15% gives 119 fraud messages in validation, enough to see a single miss, while every intent keeps at least about 30 training rows. The split is frozen after the Stage 2 gate (Tue 8 Dec, 23:59 IST).
- **What would change this decision:** a leak check failure once `data/field_b.csv` exists. `src/data.py` then drops the overlapping training texts, and we record a new entry.

### DEC-002 Training texts that also appear in the frozen test

- **Date and owner:** Mon 7 Dec, <Data and Evaluation Owner>. **Reviewed by:** <name>.
- **P, Partition:** the leak check on the DEC-001 split.
- **R, Reference first:** 22 training texts also appear in `data/frozen_test.csv`, for example "Where can I use my card?".
- **O, One change considered:** dropping the 22 rows from training.
- **V, Verified:** not applicable. The frozen test is not run before Thursday.
- **Alternatives eliminated:** (a) Drop them. This means choosing training data by looking at the test set, which is itself a form of tuning on the test. (b) Drop them from the test. The test is the client's file, hash-checked, and cannot change.
- **E, Explain and record:** keep the 22 rows. They come from the public Banking77 train file the bank pointed us to, and they can inflate the frozen-test result by at most 22 of 3,380 messages (0.7%). This goes in the README's known limitations.
- **What would change this decision:** the client asking us to exclude them.

### DEC-003 The bank's keyword router as the first reference

- **Date and owner:** Mon 7 Dec, <Baseline and Operating-Point Owner>. **Reviewed by:** <name>.
- **P, Partition:** `data/splits/val.csv` from DEC-001.
- **R, Reference first:** `python src/keyword_router.py --input data/splits/val.csv --out results/val/keyword.csv`, scored into `results/val/keyword.json`:
  - Fraud missed: 45 of 119 (limit at most 1 of 119), FAIL.
  - Out of scope auto-routed: 2 of 100, PASS.
  - Misroutes among auto-routed: 265 of 1,137 (23.3%), FAIL.
  - Auto-routed: 71.3%, PASS.
  - Cost: Rs 66,518 per 1,000, FAIL.
- **O, One change:** none. This is the reference.
- **V, Verified:** field sample A is scored on Wednesday.
- **Alternatives eliminated:** not applicable for a reference.
- **E, Explain and record:** the client's first claim, "about one message in five lands in the wrong queue", is close to what we measure: 23.3% of auto-routed validation messages are misrouted. Of the 119 fraud messages, the router sends 46 to FRAUD, 28 to HUMAN, 20 to CARDS, 16 to CASH, 7 to CHARGES and 2 to TRANSFERS. The 45 fraud misses alone cost Rs 90,000 at Rs 2,000 each. Fraud is the term any learned system must fix first.
- **What would change this decision:** nothing. Every later system is compared against this reference.
