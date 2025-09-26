import requests
import streamlit as st

BACKEND = "http://127.0.0.1:8000"

st.set_page_config(page_title="Game Tester POC", layout="centered")
st.title("Multi-Agent Game Tester — POC")


# ---- Safe JSON Response Helper ----
def safe_json_response(r: requests.Response, action: str = "") -> dict:
    try:
        return r.json()
    except Exception:
        st.error(f"[{action}] Backend did not return JSON. "
                 f"Status={r.status_code}, Raw={r.text[:300]}")
        return {"error": "Invalid backend response", "status_code": r.status_code}


# ---- Actions ----
col1, col2 = st.columns(2)

with col1:
    if st.button("Generate Plan (24+)"):
        try:
            r = requests.post(f"{BACKEND}/plan", timeout=60)
            st.session_state["plan"] = safe_json_response(r, "plan")
            if "candidates" in st.session_state["plan"]:
                st.success(f"Generated {len(st.session_state['plan']['candidates'])} candidates")
        except Exception as e:
            st.error(f"Request failed: {e}")

with col2:
    top_n = st.number_input("Top N", min_value=1, max_value=20, value=10)
    if st.button("Rank & Select Top N"):
        try:
            r = requests.post(f"{BACKEND}/rank", params={"top_n": top_n}, timeout=60)
            st.session_state["rank"] = safe_json_response(r, "rank")
            if "ranked" in st.session_state.get("rank", {}):
                st.session_state["selected"] = st.session_state["rank"]["ranked"]
                st.success(f"Selected {len(st.session_state['selected'])} tests")
        except Exception as e:
            st.error(f"Request failed: {e}")

st.divider()

if st.button("Execute Tests (Parallel)"):
    with st.spinner("Running executors..."):
        try:
            r = requests.post(f"{BACKEND}/execute", timeout=300)
            st.session_state["exec"] = safe_json_response(r, "execute")
            if "executed" in st.session_state["exec"]:
                st.success(f"Executed: {st.session_state['exec']['executed']}")
        except Exception as e:
            st.error(f"Request failed: {e}")

if st.button("Produce Report"):
    try:
        r = requests.post(f"{BACKEND}/report", timeout=60)
        st.session_state["report"] = safe_json_response(r, "report")
        if "path" in st.session_state["report"]:
            st.success(f"Report saved to: {st.session_state['report']['path']}")
    except Exception as e:
        st.error(f"Request failed: {e}")

st.divider()


# ---- Display Results ----
if "plan" in st.session_state:
    st.subheader("Plan preview")
    st.json(st.session_state["plan"])

if "rank" in st.session_state:
    st.subheader("Ranking preview")
    st.json(st.session_state["rank"])

if "exec" in st.session_state:
    st.subheader("Execution validations")
    st.json(st.session_state["exec"])

if "report" in st.session_state:
    st.subheader("Final Report")
    st.json(st.session_state["report"].get("report", {}))

    # Simple artifacts table
    tests = st.session_state["report"].get("report", {}).get("tests", [])
    if tests:
        st.subheader("Artifacts")
        for t in tests[:10]:
            st.markdown(f"- **Test:** {t['id']} — **Agent:** {t['agent']} — **Verdict:** {t['verdict']}")
            ev = t.get("evidence", {})
            for k, v in ev.items():
                if v:
                    st.markdown(f"  - **{k}:** `{v}`")
