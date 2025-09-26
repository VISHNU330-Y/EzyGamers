from __future__ import annotations
from typing import List, Dict, Any
from datetime import datetime
import random

from pydantic import BaseModel
from backend.models import TestCase, PlanResponse
from backend.utils import new_run_id

TARGET_URL = "https://play.ezygamers.com/"

# Force local mode: no LangChain, no API keys required
def _lc_available() -> bool:
    return False

def _local_generate(n: int) -> List[TestCase]:
    cases: List[TestCase] = []
    variants = [
        {"name": "start-easy", "expected": "Success"},
        {"name": "start-medium", "expected": "Success"},
        {"name": "start-hard", "expected": "Try Again"},
    ]
    for i in range(n):
        v = variants[i % len(variants)]
        steps = [
            {"action": "navigate", "target": TARGET_URL},
            {"action": "wait_for_selector", "selector": "canvas,#root,.board"},
            {"action": "click", "selector": ".start-button", "optional": True},
            {"action": "input", "selector": "input[type='number']", "value": str((i % 9) + 1), "optional": True},
            {"action": "submit", "selector": ".submit-button", "optional": True},
            {"action": "assert_contains_any", "selector": ".status,.toast", "expected_any": [v["expected"], "Completed", "Score"]}
        ]
        cases.append(TestCase(
            id=f"TC-{i+1:03d}",
            title=f"Variant {v['name']} #{i+1}",
            description="Locally generated candidate case for puzzle interactions.",
            steps=steps,
            tags=["auto", "local"],
            expected_outcomes=[v["expected"]],
            priority=random.uniform(0.3, 0.9),
        ))
    return cases

class PlannerAgent(BaseModel):
    count: int = 24

    def plan(self) -> PlanResponse:
        # Always use local generator
        candidates = _local_generate(self.count)
        return PlanResponse(
            run_id=new_run_id("plan"),
            candidates=candidates,
            generated_at=datetime.utcnow()
        )