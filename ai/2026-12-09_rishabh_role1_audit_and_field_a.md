# Stage 3 (Role 1) audit and field sample A with an AI assistant

- **Who, tool, purpose:** Rishabh, with an AI coding assistant running in my local repository. Used to audit my Day 1 and Day 2 work and complete the Role 1 tasks for the Wed 9 Dec gate.

## What I asked for

1. Check every Role 1 deliverable from 7 and 8 Dec (built data and hashes, `.gitignore`, the split and leak check, `docs/DATA_AUDIT.md`, the prediction-file helpers, `docs/ERROR_SHEET.csv`) and fix what is missing.
2. Confirm the validation ids have not changed, and score field sample A for every system whose saved model is in the repository.
3. Prepare the main video: join the chapter clips if present, otherwise a join-and-compress script, the chapter table in the README and talking points for my chapter.
4. Update DEC-006 (what counts as a fair test), my CONTRIBUTIONS block and this log; run `tools/pm_review.py --dry-run --no-llm` and `tools/snapshot.py`; check my scope against `prompts/04_strict_evaluator.md`.

Rules I gave it: no commits or pushes, no edits in `client/`, no hand-edited result files, nothing staged from `data/raw/` or `snapshot.md`, no training or tuning on the frozen test or the field samples, no `accept.py test`, and no change to split ids without asking me.

## Summary of what it did

- **Checked, no change needed:** the SHA-256 of `data/frozen_test.csv` (3,380 rows) and `data/field_a.csv` (360 rows) match `client/build_data.py`; `oos_val.csv` and `oos_train.csv` have 100 rows each. The leak check passes (0 validation rows in training, 0 field A rows in training). The validation fingerprint still matches `src/settings.py`. `results/val/keyword.csv` and `results/val/baseline.csv` hold exactly the 1,595 validation ids, in order. The prediction helpers in `src/predictions.py` enforce the scorer's contract.
- **Added `src/evaluate_field_a.py`:** loads `models/baseline_v1.joblib` and the operating point from `src/settings.py`, predicts field A without retraining, writes `results/field/a_<system>.csv` and checks it. It reproduced the committed `results/field/a_baseline.csv` exactly (0 of 360 queues differ), so the committed file was kept and scored with `client/accept.py score` into `results/field/a_baseline.json`. It lists what the neural model still needs.
- **`docs/DATA_AUDIT.md`:** added message-length statistics for every scored file, the validation queue mix, a full overlap table between all files (4 validation texts and 1 field A text also appear in the frozen test), and a field A section. Section 6 (the 50-message label read) stays open: the two columns must be filled by Chetan and me by hand.
- **`docs/DECISIONS.md`:** DEC-006 (what counts as a fair test), and the reviewer of DEC-001, DEC-002 and DEC-004 taken from the merges of pull requests #2 and #3.
- **Video:** no clips were in `video/` yet and ffmpeg is not installed on my machine, so it wrote `video/join_and_compress.ps1` and `video/role1_talking_points.md`, and added the chapter table to the README with start times still to fill.
- **Other:** `.gitignore` now also ignores `video/raw/`, more secret-file patterns and tool caches; my CONTRIBUTIONS block and the 7 and 8 Dec logs were completed.

## What I used and rejected

- Used: all of the above, after reading each diff.
- Rejected: regenerating `docs/ERROR_SHEET.csv` from the baseline today. The baseline has only 9 validation misroutes, so the 30-row rule of DEC-004 cannot be met from it alone; the team decides on Thu 10 Dec whether the sheet combines systems, and that goes in a new decision entry.
- Rejected: writing any marks into `data/audit_sample_50.csv`. The label read has to be two people's independent judgement.

## What I verified, and how

- `python client/accept.py leaks --train data/splits/train.csv --val data/splits/val.csv`: passes, same counts as the audit.
- `python src/predictions.py fingerprint`: PASS.
- `python src/predictions.py check --pred results/field/a_baseline.csv --gold data/field_a.csv`: OK.
- `python client/accept.py score --gold data/field_a.csv --pred results/field/a_baseline.csv --out results/field/a_baseline.json`: the numbers in the README and DEC-006 are copied from that file.
- `python tools/pm_review.py --dry-run --no-llm`: no FAIL; the Role 1 warnings left are the main video and its chapter times.
- `git status`: nothing committed, nothing from `data/raw/` or `snapshot.md` staged.
