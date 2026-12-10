# <Product name>: support inbox triage for an Indian digital bank

<One paragraph, three sentences at most. Who uses this, what it decides for every message, and what it saves the bank, in the client's money. Write it last, when you have the numbers.>

Build 3, Cohort 2, IIT Gandhinagar PG Diploma in AI-ML and Agentic AI Engineering. The client and every business figure are invented for teaching. Freshworks and Freshdesk are named to make the scenario concrete; Freshworks did not supply this project or its data.

## Comparison on validation (Stage 3)

Validation split, 1,595 messages (119 fraud, 100 out of scope); limits scaled to this size. Each system at its own operating point. Numbers from `results/val/*.json`, written by `client/accept.py score`.

| System | Threshold | Fraud missed (limit 1 of 119) | Out of scope auto-routed (limit 10 of 100) | Misroutes among auto-routed (limit 3%) | Auto-routed (at least 70%) | Cost per 1,000 (below Rs 12,000) | All five terms |
|---|---|---|---|---|---|---|---|
| Keyword router (the client's) | none | 45 | 2 | 23.3% | 71.3% | Rs 66,518 | Fail |
| TF-IDF plus logistic regression | 0.70 | 0 | 3 | 0.8% | 72.5% | Rs 3,521 | Pass |
| PyTorch model | 0.90 | 0 | 6 | 1.3% | 77.4% | Rs 3,110 | Pass |

On field sample A (360 messages by other writers, `results/field/a_*.json`) both models fall short: the baseline misses 1 of 90 fraud messages and costs Rs 15,289 per 1,000; the neural model misses 9 of 90 and costs Rs 58,689. The neural model wins on validation but does not hold up on new wording, so we currently recommend the baseline (DEC-005, DEC-007).

## Verdict on the frozen test

Frozen-test runs at tag `v1-freeze`: predictions made at commit `4df648a` (clean tree), results committed in `6232288`, written by `client/accept.py test`, one run per system (`results/test_runs.log`). Numbers copied from `results/final/*.json`.

| System | Fraud missed (of 240), limit 4 | Out-of-scope auto-routed (of 300), limit 30 | Misroutes among auto-routed, limit 3% | Auto-routed, at least 70% | Cost per 1,000, below Rs 12,000 | Verdict |
|---|---|---|---|---|---|---|
| Keyword router (the client's) | 84 | 9 | 547 of 2,418 (22.6%) | 2,418 of 3,380 (71.5%) | Rs 59,593 | FAIL |
| TF-IDF plus logistic regression | 0 | 8 | 13 of 2,420 (0.5%) | 2,420 of 3,380 (71.6%) | Rs 3,562 | PASS |
| PyTorch model | 1 | 18 | 24 of 2,631 (0.9%) | 2,631 of 3,380 (77.8%) | Rs 3,535 | PASS |

We recommend the bank ships the TF-IDF plus logistic regression baseline: it misses no fraud messages on the frozen test (the PyTorch model misses 1), and on field sample A it misses 1 of 90 fraud messages against the PyTorch model's 9.

<One sentence: which system you recommend the bank ships, and the single number that decides it.>

## How to run it

```
bash setup.sh                     # CPU-only PyTorch and the libraries
python client/build_data.py       # downloads and checks the data; builds the frozen test
<command>                         # route one message with the saved model, no training
<command>                         # reproduce every result file from scratch
<command>                         # regenerate the threshold trade-off chart
```

<State how long each command takes on a 2-core Codespace. A stranger should be able to clone and run this in under five minutes.>

## Architecture

<Replace this paragraph with your own diagram, as an image in `docs/` or a Mermaid block: every component from an incoming message to a queue or a person, the saved models, the settings file and the scorer. Then explain in two or three sentences how a message flows through it.>

## Decisions that shaped the system

| Decision | Alternatives eliminated, with numbers | Entry |
|---|---|---|
| <operating point for the baseline> | | `docs/DECISIONS.md` DEC-00n |
| <operating point for the neural model> | | |
| <the one change from the error sheet> | | |

**Stopping rule for the neural model:** Keep the weights from the epoch with the lowest validation loss; stop when validation loss has not improved for 3 epochs in a row (patience 3). Training stopped at epoch 13; best epoch 10.

## Field samples

| Sample | What it is | Result | Evidence |
|---|---|---|---|
| A | 360 banking and card messages written for another dataset | Baseline: auto-routed 78 of 360 (21.7%), misroutes 3 of 78 (3.8%), fraud sent to a wrong queue 1 of 90, Rs 15,289 per 1,000. Neural: not scored yet | `results/field/a_baseline.json` |
| B | <n> messages written by people outside the team; labeller agreement <x>% (kappa <y>) | | `results/field/` |

<Two sentences: what the field samples say about the client's third claim.>

### How field sample A is evaluated (Data and Evaluation Owner)

- Field A is never trained or tuned on. Each saved model predicts it at the operating point chosen on validation, and the client's scorer produces the numbers:

  ```
  python src/evaluate_field_a.py
  python client/accept.py score --gold data/field_a.csv --pred results/field/a_baseline.csv --out results/field/a_baseline.json
  ```

- `src/evaluate_field_a.py` loads `models/baseline_v1.joblib` and the threshold and fraud guard from `src/settings.py`, writes `results/field/a_<system>.csv` and checks it against the scorer's contract. It reproduces the committed baseline predictions exactly (0 of 360 queues differ). The neural model is added there once its saved model lands.
- Same baseline, validation against field A (`results/val/baseline.json`, `results/field/a_baseline.json`):

| Term | Validation (1,595) | Field A (360) |
|---|---|---|
| Fraud sent to a wrong queue | 0 of 119 | 1 of 90 |
| Out of scope auto-routed | 3 of 100 | not applicable (none in field A) |
| Misroutes among auto-routed | 9 of 1,157 (0.8%) | 3 of 78 (3.8%) |
| Auto-routed | 72.5% | 21.7% |
| Cost per 1,000 | Rs 3,521 | Rs 15,289 |

- Why these three files make a fair test: `docs/DECISIONS.md` DEC-006. The split, the leak check and the data audit: DEC-001, DEC-002 and `docs/DATA_AUDIT.md`.

## Known limitations

- <Each limitation in one line, with the evidence or the reason you could not test it.>
- 22 training texts also appear in the frozen test; they can lift the frozen-test result by at most 22 of 3,380 messages (0.7%). Evidence: `python client/accept.py leaks`, DEC-002.
- Banking77 has no Indian payment vocabulary: 0 training rows mention UPI, KYC, rupees, NEFT or IMPS (`docs/DATA_AUDIT.md`, section 7). Field sample B is the only test of that gap.
- Field sample A covers five of the seven queues and has no out-of-scope messages, so it cannot test the TOPUPS, CASH or out-of-scope terms.

## Team and roles

| Member | GitHub | Role | Main video chapter |
|---|---|---|---|
| Rishabh Kothari | Rishabh-Kothari-tech | Data and Evaluation Owner | Chapter 2 |
| Arsum Javaid | arsumjavaid-cs | Baseline and Operating-Point Owner | Chapter 3,6 |
| Chetan Verma | chetanverma-bit | Neural Model Owner | Chapter 4 |
| Siddhi Zawar | siddhi-zawar | Product and Field Owner | Chapter 1,5 |

Who did what, with pull request numbers: `docs/CONTRIBUTIONS.md`.

## Videos

Main video, `video/main.mp4`, <length>. Chapters: <mm:ss member, part>; <...>.

| Start | Chapter | Member | Part |
|---|---|---|---|
| 00:00 | 1 | <member> | The client's problem in its money: the five terms and the cost of a fraud message in a wrong queue |
| <mm:ss> | 2 | Rishabh Kothari | Data, the leak-free split, the leak check, what counts as a fair test, field sample A |
| <mm:ss> | 3 | Arsum Javaid | Keyword router and baseline, and how the operating point was chosen |
| <mm:ss> | 4 | Chetan Verma | The neural model, its loss curve and stopping rule, and its own operating point |
| <mm:ss> | 5 | Siddhi Zawar | Field sample B, labeller agreement, and what the field samples say about the third claim |
| <mm:ss> | 6 | <member> | Where we stand against the terms on validation, and the change planned for Thursday |

The start times come from `video/join_and_compress.ps1`, which joins the clips in `video/raw/`, compresses them below 50 MiB and prints this table.

Top-up video, `video/topup.mp4`, <length>. Changes shown, each with its commits: <change: commit hashes>; <...>.

## How we used AI

<Three or four sentences: which tools, for what, what you rejected, and where the chats are kept (`ai/`).>

## Data sources and licences

- Banking77: Casanueva et al. (2020), "Efficient Intent Detection with Dual Sentence Encoders", PolyAI. CC BY 4.0. https://github.com/PolyAI-LDN/task-specific-datasets
- CLINC150: Larson et al. (2019), "An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction", EMNLP. CC BY 3.0. https://github.com/clinc/oos-eval
- Field sample B: messages written for this project by people outside the team, with personal details removed.

The files in `client/` come from the client and are used unchanged.
