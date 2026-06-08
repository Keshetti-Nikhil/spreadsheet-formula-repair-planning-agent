"""Typed specs and results for the formula-repair agent bench."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Op(StrEnum):
    IDENT = "ident"
    ADD = "add"
    SUB = "sub"
    MUL = "mul"
    DIV = "div"


class Strategy(StrEnum):
    NO_FEEDBACK = "no_feedback"
    ERROR_FEEDBACK = "error_feedback"
    TEST_DRIVEN = "test_driven"
    TEST_DRIVEN_ROLLBACK = "test_driven_rollback"


class DataSpec(BaseModel):
    n_tasks: int = Field(default=190, ge=1)
    n_cells: int = Field(default=34, ge=6)
    n_bugs: int = Field(default=5, ge=1)
    assertion_frac: float = Field(default=0.45, ge=0.05, le=1.0)
    max_candidates: int = Field(default=24, ge=2)
    seed: int = Field(default=11037)


class StrategyResult(BaseModel):
    strategy: Strategy
    repair_success: float  # buggy cells restored to the correct value
    error_free_rate: float  # buggy cells that no longer raise an error
    silent_wrong_rate: float  # error-free but wrong value (the trap)
    regression_rate: float  # tasks where a fix broke a previously-correct assertion
    avg_iterations: float
    n_buggy_cells: int
