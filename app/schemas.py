"""Контракти даних між агентами."""

from typing import Literal

from pydantic import BaseModel, Field


class Smell(BaseModel):
    id: str = Field(description="S1, S2, ...")
    name: str = Field(description="Code smell name from Fowler, in English")
    line: int = Field(ge=1, description="Line number in the numbered code")
    reason: str = Field(description="One sentence: why it is a smell here")


class SmellReport(BaseModel):
    smells: list[Smell]


class Step(BaseModel):
    order: int = Field(ge=1)
    technique: str = Field(description="Refactoring name from the allowed catalog")
    smell_id: str = Field(description="id of the smell this step removes")
    action: str = Field(description="What exactly to change, one or two sentences")


class Plan(BaseModel):
    steps: list[Step]


class Risk(BaseModel):
    step: int
    level: Literal["low", "medium", "high"]
    description: str = Field(description="What can change in behaviour")


class RiskReport(BaseModel):
    risks: list[Risk]


class TestPlan(BaseModel):
    tests: list[str] = Field(
        description="Characterization tests to write before refactoring: input "
        "and expected current result"
    )


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"]
    comments: list[str] = Field(description="Specific changes the planner must make")
