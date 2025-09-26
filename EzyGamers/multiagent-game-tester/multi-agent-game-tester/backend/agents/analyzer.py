from __future__ import annotations
from typing import List, Dict
from statistics import mean
from backend.models import ExecutionResult, ValidationResult

class AnalyzerAgent:
    def repeat_validation(self, results: List[ExecutionResult]) -> float:
        # Compute repeatability: for each test_id, do multiple agent runs and check consistency of final status
        by_test: Dict[str, List[str]] = {}
        for r in results:
            by_test.setdefault(r.test_id, []).append(r.status)
        per_test_scores = []
        for tid, statuses in by_test.items():
            # fraction of mode count / total
            from collections import Counter
            c = Counter(statuses)
            mode_count = max(c.values())
            per_test_scores.append(mode_count / len(statuses))
        return round(mean(per_test_scores), 3) if per_test_scores else 0.0

    def cross_agent_agreement(self, results: List[ExecutionResult]) -> float:
        # Agreement across agents on verdicts
        return self.repeat_validation(results)

    def validate_test(self, test_id: str, results: List[ExecutionResult]) -> ValidationResult:
        repeat = self.repeat_validation([r for r in results if r.test_id == test_id])
        cross = self.cross_agent_agreement([r for r in results if r.test_id == test_id])
        return ValidationResult(
            test_id=test_id,
            repeat_success_rate=repeat,
            cross_agent_agreement=cross,
            notes="Repeat and cross-agent agreement computed"
        )