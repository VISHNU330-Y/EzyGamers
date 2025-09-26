from __future__ import annotations
import asyncio
from typing import List
from backend.models import TestCase, ExecutionResult
from backend.agents.executor import ExecutorAgent

class OrchestratorAgent:
    def __init__(self, agent_ids: List[str] | None = None):
        # default to 3 executors
        self.agent_ids = agent_ids or ["A1", "A2", "A3"]

    async def execute_tests(self, tests: List[TestCase]) -> List[ExecutionResult]:
        results: List[ExecutionResult] = []

        async def run_with_agent(agent_id: str, test: TestCase) -> ExecutionResult:
            executor = ExecutorAgent(agent_id)
            return await executor.run(test)

        # Run each test across all agents (for cross-agent validation)
        for test in tests:
            coros = [run_with_agent(aid, test) for aid in self.agent_ids]
            agent_results = await asyncio.gather(*coros, return_exceptions=False)
            results.extend(agent_results)

        return results