from __future__ import annotations
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class TestCase(BaseModel):
    id: str
    title: str
    description: str
    steps: List[Dict[str, Any]]
    tags: List[str] = Field(default_factory=list)
    expected_outcomes: List[str] = Field(default_factory=list)
    priority: float = 0.0

class PlanResponse(BaseModel):
    run_id: str
    candidates: List[TestCase]
    generated_at: datetime

class RankResponse(BaseModel):
    run_id: str
    ranked: List[TestCase]
    top_n: int

class ExecutionArtifact(BaseModel):
    screenshot_path: Optional[str] = None
    dom_path: Optional[str] = None
    console_path: Optional[str] = None
    network_path: Optional[str] = None
    extra: Dict[str, Any] = Field(default_factory=dict)

class ExecutionStepResult(BaseModel):
    step_index: int
    status: str  # "ok" | "error"
    message: Optional[str]
    artifacts: Optional[ExecutionArtifact]

class ExecutionResult(BaseModel):
    test_id: str
    agent_id: str
    status: str  # "pass" | "fail" | "error"
    steps: List[ExecutionStepResult]
    started_at: datetime
    ended_at: datetime

class ValidationResult(BaseModel):
    test_id: str
    repeat_success_rate: float
    cross_agent_agreement: float
    notes: Optional[str]

class Report(BaseModel):
    run_id: str
    timestamp: datetime
    summary: Dict[str, Any]
    tests: List[Dict[str, Any]]