# Live demo: design (v2, step 1)

Date: 11 Dec 2026. Owner: Arsum Javaid. Size: a small change (one new app, no model change).

## Why
At the presentation the judge asked for a working demo. Today the only demo is `python src/predict.py` in a terminal, which a judge or recruiter cannot try on their own. A public web page with a text box lets anyone type a support message and see where it goes, and the same link can go on the README, a CV and GitHub.

## Goals
- A web page: type a message, press Submit, see the decision (one of 7 queues, or HUMAN).
- Show *why*: the chance for each of the 7 queues, and a plain reason line ("sent: top queue 0.95 is above 0.70", "person: top queue below 0.70", "person: fraud chance 0.32 is above the 0.20 guard", "person: no letters or digits").
- Give the same answers as `src/predict.py` at `v1-freeze` (same saved model, same settings, same `decide()`).
- A free public link on Hugging Face Spaces.
- A few example messages to click, including Hinglish and an off-topic one, so a visitor sees both a send and a hand-over.

## Non-goals
- No new model and no retraining. v2 models will later replace the model file; the page stays.
- No change to `src/`, `models/` or `results/`.
- No accounts, no database.

## Anti-goals (a failure even if it works)
- Answers that differ from the frozen model.
- Storing what visitors type. The page says messages are not saved.
- Code a teammate cannot explain line by line.

## Approaches considered
1. **Gradio + Hugging Face Spaces (chosen by Arsum).** Gradio is built for ML demos; Spaces hosts it free at a public URL. Standard practice for ML portfolios.
2. Streamlit + Streamlit Community Cloud: similar, more code for the same page, built for dashboards.
3. Gradio inside the Codespace only: link dies when the Codespace stops; not portfolio-ready.

## Design
- `app.py` at the repo root (Spaces runs `app.py` from the root). Kaggle-style, top to bottom, section headers and comments.
  - Loads `models/baseline_v1.joblib` once.
  - Reuses `src/settings.py` (threshold 0.70, guard 0.20) and `src/operating_point.py` (`intents_to_queues`, `decide`), so the logic lives in one place.
  - Same empty-input guardrail as `predict.py`.
  - Output 1: the decision in large text. Output 2: a `gr.Label` with the 7 queue chances. Output 3: the reason line.
  - Footer: model name, `v1-freeze`, cut-off and guard, "messages are not stored", link to the GitHub repo.
- `requirements.txt` for the Space: `gradio`, plus `scikit-learn` pinned to the version that saved the model (a joblib model can break or change under a different scikit-learn version), `numpy`, `joblib`.
- The Space holds only what the app needs: `app.py`, `requirements.txt`, `src/settings.py`, `src/operating_point.py`, `client/intent_to_queue.csv`, `models/baseline_v1.joblib`, and a short README with the Space settings block.
- Keeping the saved model safe (it was saved with scikit-learn 1.9.1, recorded inside the file):
  1. Pin `scikit-learn==1.9.1` exactly, and pin numpy to the version in the Codespace that saved it.
  2. Load the model with warnings turned into errors, so a version mismatch stops the app instead of quietly giving different answers.
  3. Golden check: `tools/check_demo.py` routes all 1,595 validation messages through the app's function and compares them with `results/val/baseline.csv` (queue and confidence to 4 decimals). Run it in the Codespace before every upload; any difference blocks publishing.
- Check before publishing: the golden check above, plus the 3 demo messages through both `app.py` and `predict.py`.
- Git: branch `v2/demo-app` from `main`, one PR, merged by a teammate.

## Left to the builder
- Exact wording of labels and examples.
- How the files reach the Space (web upload or `huggingface-cli upload`).

## Update, 11 Dec evening: hosting moved to Streamlit Community Cloud
Hugging Face now requires a paid plan for Gradio Spaces on free accounts (only static Spaces stay free). Arsum chose Streamlit Community Cloud: free, deploys straight from the GitHub repo, still Python, so the v2 transformer model will fit too. Trade-off: an app with no visitors goes to sleep and takes about half a minute to wake.

What changed:
- The routing logic moved from `app.py` to `demo/router.py` (unchanged code); the page is `demo/streamlit_app.py`.
- Tests: `tests/test_router.py`. Golden check: `tools/check_demo.py` (unchanged).
- `demo/requirements.txt` is written by `tools/pin_demo_requirements.sh` from the versions that just passed the golden check (Streamlit Cloud reads the requirements file next to the app first).
- `.streamlit/config.toml` turns off Streamlit's usage statistics.
- The Hugging Face files (`space/`, `tools/build_space.sh`) are removed.
