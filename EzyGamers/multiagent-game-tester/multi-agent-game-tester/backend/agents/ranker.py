from __future__ import annotations
from typing import List
from pydantic import BaseModel
from backend.models import TestCase, RankResponse

class RankerAgent(BaseModel):
    top_n: int = 10

    def rank(self, candidates: List[TestCase]) -> RankResponse:
        # Simple ranking: priority desc then variety by tags
        ranked = sorted(candidates, key=lambda c: (c.priority, len(set(c.tags))), reverse=True)
        return RankResponse(run_id="rank-" + candidates[0].id if candidates else "rank-empty",
                            ranked=ranked[:self.top_n], top_n=self.top_n)