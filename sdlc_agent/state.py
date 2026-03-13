"""LangGraph state definitions for the SDLC Deep Agent."""

from __future__ import annotations

import operator
from typing import Annotated, Any

from langgraph.graph import MessagesState
from pydantic import BaseModel, Field

from sdlc_agent.models.schemas import (
    ArchitectureDesign,
    BrainstormSession,
    CodeReviewReport,
    DocumentationArtifact,
    GeneratedCode,
    GeneratedTest,
    JiraSyncResult,
    QualityReport,
    RequirementsDocument,
    SDLCPhase,
    TestCase,
)


def _merge_lists(left: list[Any], right: list[Any]) -> list[Any]:
    """Reducer that merges two lists (append-only)."""
    return left + right


class SDLCState(MessagesState):
    """
    Central state that flows through the entire SDLC graph.

    Uses LangGraph's MessagesState as base for message history,
    and adds structured artifacts for each SDLC phase.
    """

    # --- Routing / Control ---
    current_phase: SDLCPhase | None = None
    next_phases: list[SDLCPhase] = Field(default_factory=list)
    task_description: str = ""
    iteration_count: int = 0
    max_iterations: int = 50
    is_complete: bool = False
    error: str = ""

    # --- Phase Artifacts ---
    brainstorm: BrainstormSession | None = None
    requirements: RequirementsDocument | None = None
    architecture: ArchitectureDesign | None = None
    generated_code: Annotated[list[GeneratedCode], _merge_lists] = Field(default_factory=list)
    code_review: CodeReviewReport | None = None
    test_cases: Annotated[list[TestCase], _merge_lists] = Field(default_factory=list)
    generated_tests: Annotated[list[GeneratedTest], _merge_lists] = Field(default_factory=list)
    quality_report: QualityReport | None = None
    documentation: Annotated[list[DocumentationArtifact], _merge_lists] = Field(default_factory=list)
    jira_sync: JiraSyncResult | None = None

    # --- Context / Memory ---
    context: dict[str, Any] = Field(default_factory=dict)
    feedback: Annotated[list[str], _merge_lists] = Field(default_factory=list)


class RouterDecision(BaseModel):
    """Output of the orchestrator's routing decision."""

    reasoning: str = Field(description="Explanation for the routing decision")
    phases: list[SDLCPhase] = Field(description="Ordered list of phases to execute")
    parallel: bool = Field(default=False, description="Whether phases can run in parallel")
