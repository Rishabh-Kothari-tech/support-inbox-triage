# Stage 2 (Role 1) drafting with an AI assistant

- **Who, tool, purpose:** Rishabh, with a chat-based AI coding assistant. Used to draft the Role 1 work for Tue 8 Dec.
- **What I asked for:** prediction-file helpers, a reproducible way to start the error sheet, a check that the validation split never changes, my CONTRIBUTIONS block, and a decision entry for the error-sheet rule.
- **What it produced:**
  - `src/predictions.py` and `src/error_sheet.py`;
  - the new settings in `src/settings.py`;
  - `docs/ERROR_SHEET.csv`, 30 rows from the keyword router, cause tags left empty for Roles 2 and 3;
  - DEC-004 in `docs/DECISIONS.md`;
  - my block in `docs/CONTRIBUTIONS.md`.
- **What I kept and rejected:** <fill in after review>
- **What I verified, and how:** <for example: ran `python src/predictions.py check --pred results/val/keyword.csv` and `python src/predictions.py fingerprint`; ran `python src/error_sheet.py` twice and got the same sheet>
