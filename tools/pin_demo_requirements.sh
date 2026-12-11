#!/bin/bash
# Writes demo/requirements.txt: the exact library versions the live demo installs
# on Streamlit Community Cloud.
#
# WHY from THIS machine: the golden check below has just proved that, with these
# exact versions, the demo gives the same answer as the frozen model on all
# 1,595 validation messages. The cloud then installs exactly the same set.
#
# Run from the repo root, after any library upgrade:  bash tools/pin_demo_requirements.sh
set -e

# 1. Golden check first: never pin versions that change the model's answers
python tools/check_demo.py

# 2. Write the exact versions installed here
python - <<'PY' > demo/requirements.txt
import streamlit, sklearn, numpy, scipy, joblib, pandas
print("# Written by tools/pin_demo_requirements.sh after the golden check passed. Do not edit by hand.")
print(f"streamlit=={streamlit.__version__}")
print(f"scikit-learn=={sklearn.__version__}")
print(f"numpy=={numpy.__version__}")
print(f"scipy=={scipy.__version__}")
print(f"joblib=={joblib.__version__}")
print(f"pandas=={pandas.__version__}")
PY
echo "demo/requirements.txt:"
cat demo/requirements.txt
python -c "import sys; print('Pick this Python version when deploying:', sys.version.split()[0])"
