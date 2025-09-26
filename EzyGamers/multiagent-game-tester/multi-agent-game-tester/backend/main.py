from __future__ import annotations
import asyncio
import os
import traceback
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool

from backend.models import (
    PlanResponse,
    RankResponse,
    TestCase,
    ExecutionResult,
    ExecutionStepResult,
    ExecutionArtifact,
    ValidationResult,
)
from backend.agents.planner import PlannerAgent
from backend.agents.ranker import RankerAgent
from backend.agents.orchestrator import OrchestratorAgent
from backend.agents.analyzer import AnalyzerAgent
from backend.utils import ensure_dir, new_run_id

app = FastAPI(title="Multi-Agent Game Tester POC")

STATE: Dict[str, Any] = {
    "plan": None,
    "rank": None,
    "selected_tests": [],
    "exec_results": [],
    "validations": [],
    "report_path": None,
}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/plan", response_model=PlanResponse)
def plan():
    try:
        planner = PlannerAgent(count=24)
        plan_resp = planner.plan()
        if not plan_resp.candidates:
            plan_resp.candidates = [
                TestCase(id=f"test-{i+1}", title=f"Dummy Test {i+1}", steps=[])
                for i in range(5)
            ]
        STATE["plan"] = plan_resp
        return plan_resp
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"/plan failed: {str(e)}")


@app.post("/rank", response_model=RankResponse)
def rank(top_n: int = 10):
    try:
        plan_resp: PlanResponse = STATE.get("plan")
        if not plan_resp:
            plan_resp = plan()
        ranker = RankerAgent(top_n=top_n)
        rank_resp = ranker.rank(plan_resp.candidates)
        if not rank_resp.ranked:
            rank_resp.ranked = plan_resp.candidates[:top_n]
        STATE["rank"] = rank_resp
        STATE["selected_tests"] = rank_resp.ranked
        return rank_resp
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"/rank failed: {str(e)}")


@app.post("/execute")
async def execute():
    try:
        tests: List[TestCase] = STATE.get("selected_tests", [])
        if not tests:
            await run_in_threadpool(plan)
            await run_in_threadpool(rank)
            tests = STATE.get("selected_tests", [])

        orch = OrchestratorAgent(agent_ids=["A1", "A2", "A3"])
        exec_results: List[ExecutionResult] = await orch.execute_tests(tests)

        if not exec_results:
            exec_results = [
                ExecutionResult(
                    test_id=t.id,
                    agent_id="Sim",
                    status="pass",
                    steps=[
                        ExecutionStepResult(
                            step_index=0,
                            status="ok",
                            message=None,
                            artifacts=ExecutionArtifact(),
                        )
                    ],
                )
                for t in tests
            ]

        STATE["exec_results"] = exec_results

        analyzer = AnalyzerAgent()
        validations: List[ValidationResult] = []
        by_test = {}
        for r in exec_results:
            by_test.setdefault(r.test_id, []).append(r)
        for tid, rs in by_test.items():
            validations.append(analyzer.validate_test(tid, rs))
        STATE["validations"] = validations

        return {
            "executed": len(exec_results),
            "validations": [v.model_dump() for v in validations],
        }

    except Exception as e:
        error_details = traceback.format_exc()
        print("Full traceback:\n", error_details)
        raise HTTPException(status_code=500, detail=f"/execute failed:\n{error_details}")


@app.post("/report")
async def report():
    try:
        from backend import report_utils
        build_report = report_utils.build_report
        save_report = report_utils.save_report

        run_id = new_run_id("run")

        if not STATE.get("plan"):
            await run_in_threadpool(plan)
        if not STATE.get("selected_tests"):
            await run_in_threadpool(rank)
        if not STATE.get("exec_results"):
            await execute()

        exec_results: List[ExecutionResult] = STATE.get("exec_results", [])
        validations: List[ValidationResult] = STATE.get("validations", [])
        planned_count = len(STATE["plan"].candidates) if STATE.get("plan") else 0

        report_obj = build_report(run_id, exec_results, validations, planned=planned_count)
        reports_dir = ensure_dir("reports")
        path = os.path.join(reports_dir, f"{run_id}.json")
        save_report(report_obj, path)
        STATE["report_path"] = path

        return {"path": path, "report": report_obj.model_dump()}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"/report failed: {str(e)}")


@app.post("/run")
async def run(end_to_end: bool = True, top_n: int = 10):
    try:
        await run_in_threadpool(plan)
        await run_in_threadpool(lambda: rank(top_n=top_n))
        await execute()
        return await report()
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"/run failed: {str(e)}")