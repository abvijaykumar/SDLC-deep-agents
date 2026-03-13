"""Orchestrator node - routes tasks to appropriate SDLC phases."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from sdlc_agent.models.schemas import SDLCPhase
from sdlc_agent.prompts.templates import ORCHESTRATOR_SYSTEM
from sdlc_agent.state import RouterDecision, SDLCState

logger = structlog.get_logger()


async def orchestrator_node(state: SDLCState, config: dict) -> dict:
    """Analyze the task and determine which SDLC phases to invoke.

    This is the entry point node that routes to appropriate specialist nodes.
    """
    from sdlc_agent.nodes._llm import get_llm

    llm = get_llm(config)

    messages = [SystemMessage(content=ORCHESTRATOR_SYSTEM)] + list(state.messages)

    # Add context about existing artifacts
    context_summary = _summarize_artifacts(state)
    if context_summary:
        messages.append(
            SystemMessage(content=f"Current artifacts in context:\n{context_summary}")
        )

    response = await llm.ainvoke(messages)

    # Parse the routing decision from the LLM response
    decision = _parse_decision(response.content)

    logger.info(
        "Orchestrator decision",
        phases=[p.value for p in decision.phases],
        parallel=decision.parallel,
        reasoning=decision.reasoning[:200],
    )

    return {
        "next_phases": decision.phases,
        "current_phase": decision.phases[0] if decision.phases else None,
        "messages": [response],
        "iteration_count": state.iteration_count + 1,
    }


def route_to_phase(state: SDLCState) -> str | list[str]:
    """Conditional edge: route to the next phase(s) based on orchestrator decision."""
    if state.is_complete or state.iteration_count >= state.max_iterations:
        return "summarize"

    if not state.next_phases:
        return "summarize"

    next_phase = state.next_phases[0]
    phase_map = {
        SDLCPhase.IDEATION: "ideation",
        SDLCPhase.REQUIREMENTS: "requirements",
        SDLCPhase.DESIGN: "design",
        SDLCPhase.IMPLEMENTATION: "implementation",
        SDLCPhase.CODE_REVIEW: "code_review",
        SDLCPhase.TESTING: "testing",
        SDLCPhase.DOCUMENTATION: "documentation",
        SDLCPhase.DEPLOYMENT: "deployment",
    }
    return phase_map.get(next_phase, "summarize")


def _summarize_artifacts(state: SDLCState) -> str:
    """Create a summary of existing artifacts for context."""
    parts = []
    if state.brainstorm:
        parts.append(f"- Brainstorm session: {state.brainstorm.topic} ({len(state.brainstorm.ideas)} ideas)")
    if state.requirements:
        parts.append(
            f"- Requirements doc: {state.requirements.title} "
            f"({len(state.requirements.requirements)} reqs, "
            f"{len(state.requirements.user_stories)} stories)"
        )
    if state.architecture:
        parts.append(
            f"- Architecture: {state.architecture.title} ({state.architecture.style})"
        )
    if state.generated_code:
        parts.append(f"- Generated code: {len(state.generated_code)} files")
    if state.code_review:
        parts.append(
            f"- Code review: quality={state.code_review.overall_quality}/10, "
            f"{len(state.code_review.findings)} findings"
        )
    if state.test_cases:
        parts.append(f"- Test cases: {len(state.test_cases)} cases")
    if state.generated_tests:
        parts.append(f"- Generated tests: {len(state.generated_tests)} files")
    if state.documentation:
        parts.append(f"- Documentation: {len(state.documentation)} documents")
    return "\n".join(parts)


def _parse_decision(content: str) -> RouterDecision:
    """Parse the orchestrator's routing decision from LLM output."""
    # Try to extract JSON from the response
    try:
        # Handle markdown code blocks
        if "```json" in content:
            json_str = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            json_str = content.split("```")[1].split("```")[0].strip()
        else:
            # Try to find JSON object in the text
            start = content.index("{")
            end = content.rindex("}") + 1
            json_str = content[start:end]

        data = json.loads(json_str)

        phases = []
        for p in data.get("phases", []):
            try:
                phases.append(SDLCPhase(p))
            except ValueError:
                logger.warning("Unknown phase in routing decision", phase=p)

        return RouterDecision(
            reasoning=data.get("reasoning", ""),
            phases=phases,
            parallel=data.get("parallel", False),
        )
    except (json.JSONDecodeError, ValueError, IndexError) as e:
        logger.warning("Failed to parse routing decision, defaulting", error=str(e))
        # Default: try to infer from the content
        return RouterDecision(
            reasoning=content[:500],
            phases=[SDLCPhase.REQUIREMENTS],
            parallel=False,
        )
