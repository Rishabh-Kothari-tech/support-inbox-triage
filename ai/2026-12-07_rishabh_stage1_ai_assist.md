# Stage 1 drafting with an AI assistant

- **Who, tool, purpose:** Rishabh, with a chat-based AI coding assistant. Used to draft the Stage 1 files before the Mon 7 Dec gate.
- **What I asked for:** build the split and leak check, implement the bank's keyword router and score it, and draft `docs/DATA_AUDIT.md`, `docs/DECISIONS.md` (DEC-001 to DEC-003) and `docs/PRD.md` with TRIAGE.
- **What it produced:**
  - `src/settings.py`, `src/data.py`, `src/keyword_router.py` and `src/audit.py`;
  - `data/splits/`, `data/audit_sample_50.csv` and `results/val/keyword.*`;
  - the three docs above.
  Every number in the docs was printed by these scripts or by `client/accept.py`.
- **Still to do by the team:**
  - the 50-message label read (audit section 6);
  - roles and owners in place of the `<...>` placeholders;
  - field sample B;
  - reviewing each file before merging it.
- **What I kept and rejected:** <fill in after review>
- **What I verified, and how:** <for example: re-ran `python src/data.py` and `accept.py leaks` and got the same counts>
