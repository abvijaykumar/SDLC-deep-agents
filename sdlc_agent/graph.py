"""Main LangGraph orchestrator - the SDLC Deep Agent graph definition."""

from __future__ import annotations

import structlog
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from sdlc_agent.nodes.code_review import code_review_node
from sdlc_agent.nodes.deployment import deployment_node
from sdlc_agent.nodes.design import design_node
from sdlc_agent.nodes.documentation import documentation_node
from sdlc_agent.nodes.ideation import ideation_node
from sdlc_agent.nodes.implementation import implementation_node
from sdlc_agent.nodes.orchestrator import orchestrator_node, route_to_phase
from sdlc_agent.nodes.requirements import jira_sync_node, requirements_node
from sdlc_agent.nodes.summarize import summarize_node
from sdlc_agent.nodes.testing import testing_node
from sdlc_agent.state import SDLCState

logger = structlog.get_logger()


def build_sdlc_graph(checkpointer: MemorySaver | None = None) -> StateGraph:
    """Build and compile the full SDLC Deep Agent graph.

    The graph follows this structure:

        [START]
           │
           ▼
      orchestrator ──→ route_to_phase ──→ [phase_node] ──→ should_continue
           ▲                                                      │
           └──────────────────────────────────────────────────────┘
                                   (if more phases)
                                        │
                                        ▼ (if done)
                                    summarize
                                        │
                                        ▼
                                      [END]

    Each phase node can also trigger Jira sync as a sub-step.
    """
    graph = StateGraph(SDLCState)

    # --- Add Nodes ---
    graph.add_node("orchestrator", orchestrator_node)
    graph.add_node("ideation", ideation_node)
    graph.add_node("requirements", requirements_node)
    graph.add_node("jira_sync", jira_sync_node)
    graph.add_node("design", design_node)
    graph.add_node("implementation", implementation_node)
    graph.add_node("code_review", code_review_node)
    graph.add_node("testing", testing_node)
    graph.add_node("documentation", documentation_node)
    graph.add_node("deployment", deployment_node)
    graph.add_node("summarize", summarize_node)

    # --- Entry Point ---
    graph.set_entry_point("orchestrator")

    # --- Orchestrator Routing ---
    graph.add_conditional_edges(
        "orchestrator",
        route_to_phase,
        {
            "ideation": "ideation",
            "requirements": "requirements",
            "design": "design",
            "implementation": "implementation",
            "code_review": "code_review",
            "testing": "testing",
            "documentation": "documentation",
            "deployment": "deployment",
            "summarize": "summarize",
        },
    )

    # --- Phase → Continue/Summarize edges ---
    # After each phase, check if there are more phases or if we should summarize
    for phase_name in [
        "ideation",
        "requirements",
        "design",
        "implementation",
        "code_review",
        "testing",
        "documentation",
        "deployment",
    ]:
        graph.add_conditional_edges(
            phase_name,
            _should_continue,
            {
                "continue": "orchestrator",
                "jira_sync": "jira_sync",
                "summarize": "summarize",
            },
        )

    # Jira sync goes back to continue check
    graph.add_conditional_edges(
        "jira_sync",
        _should_continue_after_sync,
        {
            "continue": "orchestrator",
            "summarize": "summarize",
        },
    )

    # Summarize → END
    graph.add_edge("summarize", END)

    # --- Compile ---
    compiled = graph.compile(checkpointer=checkpointer or MemorySaver())

    logger.info("SDLC graph compiled successfully")
    return compiled


def _should_continue(state: SDLCState) -> str:
    """Determine next step after a phase completes."""
    if state.is_complete:
        return "summarize"

    if state.iteration_count >= state.max_iterations:
        logger.warning("Max iterations reached", count=state.iteration_count)
        return "summarize"

    # Check if Jira sync was requested (after requirements phase)
    if (
        state.current_phase is None
        and state.requirements
        and state.requirements.user_stories
        and state.jira_sync is None
        and state.context.get("auto_sync_jira", False)
    ):
        return "jira_sync"

    # If there are more phases, continue to orchestrator
    if state.next_phases:
        return "continue"

    return "summarize"


def _should_continue_after_sync(state: SDLCState) -> str:
    """Determine next step after Jira sync."""
    if state.next_phases:
        return "continue"
    return "summarize"


def get_graph() -> StateGraph:
    """Get the default compiled SDLC graph (convenience function)."""
    return build_sdlc_graph()
