# Stage 2 (Role 1) drafting with an AI assistant

- **Who, tool, purpose:** Rishabh, with a chat-based AI coding assistant. Used to draft the Role 1 work for Tue 8 Dec.
- **What I asked for:** prediction-file helpers, a reproducible way to start the error sheet, a check that the validation split never changes, my CONTRIBUTIONS block, and a decision entry for the error-sheet rule.
- **What it produced:**
  - `src/predictions.py` and `src/error_sheet.py`;
  - the new settings in `src/settings.py`;
  - `docs/ERROR_SHEET.csv`, 30 rows from the keyword router, cause tags left empty for Roles 2 and 3;
  - DEC-004 in `docs/DECISIONS.md`;
  - my block in `docs/CONTRIBUTIONS.md`.
- **What I kept and rejected:** kept every file listed above; they were merged in pull request #3, reviewed by Arsum Javaid. Rejected breaking error-sheet ties by id, because the ids follow intent order and gave 30 rows from 4 queues with no fraud (DEC-004, alternative a).
- **What I verified, and how:** `python src/predictions.py check --pred results/val/keyword.csv` prints OK; `python src/predictions.py fingerprint` prints PASS; `python src/error_sheet.py` run twice gives the same sheet. Rechecked on Wed 9 Dec: both checks still pass, and `results/val/baseline.csv` also passes the check.
