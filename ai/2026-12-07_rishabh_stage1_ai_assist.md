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
- **What I kept and rejected:** kept the files above; they were merged in pull request #2, reviewed by Arsum Javaid. Rejected a plain random row split, because repeated texts could then sit in both train and validation (DEC-001), and rejected dropping the 22 frozen-test overlaps from training (DEC-002).
- **What I verified, and how:** `python client/accept.py leaks --train data/splits/train.csv --val data/splits/val.csv` reports 8,508 training and 1,595 validation rows, 0 validation rows in training, 0 field A rows in training, 29 repeats inside training and 22 overlaps with the frozen test, the same counts as in `docs/DATA_AUDIT.md`. The SHA-256 of `data/frozen_test.csv` and `data/field_a.csv` match the values in `client/build_data.py`.
