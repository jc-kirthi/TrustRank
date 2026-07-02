from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class JobInput(BaseModel):
    title: str = Field(default="Untitled Role")
    description: str = Field(min_length=20)
    top_k: int = Field(default=100, ge=1, le=100)


class StageStatus(BaseModel):
    name: str
    status: str
    detail: str


class CandidateResult(BaseModel):
    rank: int
    candidate_id: str
    candidate_name: str
    title: str
    location: str
    semantic_score: float
    rank_score: float
    validation_score: float
    final_score: float
    reason: str
    flags: dict[str, Any]
    
    # Member 3 parameters
    timeline_score: float = 0.0
    authenticity_score: float = 0.0
    skill_evidence_score: float = 0.0
    career_growth_score: float = 0.0
    project_complexity_score: float = 0.0
    confidence_score: float = 0.0
    timeline_issues: list[dict[str, Any]] = []
    authenticity_flags: list[dict[str, Any]] = []
    reasoning: list[str] = []


class RunResult(BaseModel):
    run_id: str
    status: str
    job: JobInput
    stages: list[StageStatus]
    summary: dict[str, Any]
    results: list[CandidateResult]
