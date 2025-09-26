from __future__ import annotations
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
import orjson

from backend.models import Report, ExecutionResult, ValidationResult
from backend.utils import ensure_dir


def build_report(
    run_id: str,
    exec_results: List[ExecutionResult],
    validations: Optional[List[ValidationResult]] = None,
    planned: Optional[int] = None,
) -> Report:
    validations = validations or []

    passed = sum(1 for r in exec_results if getattr(r, "status", None) == "pass")
    failed = sum(1 for r in exec_results if getattr(r, "status", None) == "fail")
    reproducibility_rate = (
        round(
            sum(getattr(v, "repeat_success_rate", 0.0) for v in validations)
            / len(validations),
            3,
        )
        if validations
        else 0.0
    )

    summary = {
        "planned": planned,
        "executed": len(exec_results),
        "passed": passed,
        "failed": failed,
        "reproducibility_rate": reproducibility_rate,
    }

    tests: List[Dict[str, Any]] = []
    for r in exec_results:
        steps = getattr(r, "steps", [])
        last_step = steps[-1] if steps else None
        artifacts = getattr(last_step, "artifacts", None) if last_step else None

        tests.append({
            "id": getattr(r, "test_id", "unknown"),
            "agent": getattr(r, "agent_id", "Sim"),
            "verdict": getattr(r, "status", "pass"),
            "evidence": {
                "screenshot": getattr(artifacts, "screenshot_path", None),
                "dom": getattr(artifacts, "dom_path", None),
                "console": getattr(artifacts, "console_path", None),
                "network": getattr(artifacts, "network_path", None),
            },
            "notes": "See step-level details in artifacts." if steps else "No steps executed.",
        })

    return Report(
        run_id=run_id,
        timestamp=datetime.utcnow(),
        summary=summary,
        tests=tests,
    )


def save_report(report: Report, path: str) -> str:
    ensure_dir(os.path.dirname(path))
    try:
        with open(path, "wb") as f:
            f.write(orjson.dumps(report.model_dump(), option=orjson.OPT_INDENT_2))
        return path
    except Exception as e:
        print(f"Failed to save report to {path}: {e}")
        raise