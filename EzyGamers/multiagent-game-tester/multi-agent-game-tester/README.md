# Multi-Agent Game Tester — POC

Target: https://play.ezygamers.com/

This POC builds a multi-agent testing system for a web number/math puzzle game:
- Backend: FastAPI orchestrating Planner, Ranker, Orchestrator, Executor(s), Analyzer, Report.
- Frontend: Streamlit minimal UI to trigger planning, execution, and open reports.
- Artifacts: screenshots, DOM snapshots, console logs, network events (Playwright-enabled), plus simulator fallback.

## Features
- Generate 20+ candidate test cases
- Rank and select top 10
- Execute in parallel with multiple ExecutorAgents
- Repeat runs + cross-agent validations
- Produce JSON report with verdicts, evidence, reproducibility stats, triage notes

## Quick Start
1. Create virtual environment and install requirements:
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt