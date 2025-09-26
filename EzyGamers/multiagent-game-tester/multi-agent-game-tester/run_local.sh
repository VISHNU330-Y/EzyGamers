
---

## run_local.sh

```bash
#!/usr/bin/env bash
set -e

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional for real browser execution
if command -v playwright >/dev/null 2>&1; then
  playwright install || true
fi

# Start backend
uvicorn backend.main:app --port 8000 --reload &
BACKEND_PID=$!

# Start frontend
streamlit run streamlit_app.py

# Cleanup when Streamlit exits
kill $BACKEND_PID || true