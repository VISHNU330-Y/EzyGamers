@echo off
python -m venv .venv
call .\.venv\Scripts\activate
pip install -r requirements.txt

REM Optional: playwright install
playwright install

start cmd /k uvicorn backend.main:app --port 8000 --reload
streamlit run streamlit_app.py