"""Shared graph state. `findings` is an accumulating channel — search nodes
return `{"findings": [new]}` and LangGraph appends rather than overwrites."""

from __future__ import annotations

import operator
from typing import TypedDict

from typing_extensions import Annotated


class Finding(TypedDict):
    query: str
    summary: str
    sources: list[str]


class ResearchState(TypedDict, total=False):
    topic: str
    plan: list[str]
    findings: Annotated[list[Finding], operator.add]
    iteration: int
    max_iterations: int
    report: str
