from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


class AIFit(str, Enum):
    ai_agent = "ai_agent"
    agent_assisted = "agent_assisted"
    human_led = "human_led"
    human_only = "human_only"


class Activity(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    id: str
    name: str
    description: str

    # Optional content fields — set to None when absent in source document
    stakeholders: Optional[str] = None
    systems: Optional[str] = None
    decisions: Optional[str] = None
    inputs_outputs: Optional[str] = None
    key_controls: Optional[str] = None

    # Required AI-fit fields — no activity may be delivered without these (NFR-02, FR-04)
    ai_fit: AIFit
    ai_fit_rationale: str
    ai_fit_boundary: str

    @field_validator("ai_fit_rationale", "ai_fit_boundary")
    @classmethod
    def must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be blank")
        return v


class Step(BaseModel):
    id: str
    name: str
    description: str
    activities: list[Activity]

    @field_validator("activities")
    @classmethod
    def must_have_activities(cls, v: list[Activity]) -> list[Activity]:
        if not v:
            raise ValueError("a Step must contain at least one Activity")
        return v


class Process(BaseModel):
    id: str
    name: str
    objective: str
    steps: list[Step]

    @field_validator("steps")
    @classmethod
    def must_have_steps(cls, v: list[Step]) -> list[Step]:
        if not v:
            raise ValueError("a Process must contain at least one Step")
        return v


class ProcessLibrary(BaseModel):
    name: str
    description: str
    processes: list[Process]

    @field_validator("processes")
    @classmethod
    def must_have_processes(cls, v: list[Process]) -> list[Process]:
        if not v:
            raise ValueError("a ProcessLibrary must contain at least one Process")
        return v
