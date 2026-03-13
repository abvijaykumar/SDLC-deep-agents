"""Ideation and brainstorming node."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import AIMessage, SystemMessage

from sdlc_agent.models.schemas import BrainstormSession, Idea, SDLCPhase
from sdlc_agent.prompts.templates import IDEATION_SYSTEM
from sdlc_agent.state import SDLCState

logger = structlog.get_logger()


async def ideation_node(state: SDLCState, config: dict) -> dict:
    """Run an ideation/brainstorming session."""
    from sdlc_agent.nodes._llm import get_llm

    llm = get_llm(config)

    messages = [SystemMessage(content=IDEATION_SYSTEM)] + list(state.messages)

    # Add instruction to produce structured output
    messages.append(
        SystemMessage(
            content=(
                "Based on the conversation above, conduct a brainstorming session. "
                "Output your results as a JSON object with keys: topic, method, ideas "
                "(each with title, description, category, feasibility_score, impact_score, "
                "effort_estimate, risks, opportunities), decision_matrix, and summary."
            )
        )
    )

    response = await llm.ainvoke(messages)

    # Parse structured output
    brainstorm = _parse_brainstorm(response.content)

    logger.info(
        "Ideation complete",
        topic=brainstorm.topic,
        num_ideas=len(brainstorm.ideas),
    )

    # Advance to next phase
    remaining = state.next_phases[1:] if len(state.next_phases) > 1 else []

    return {
        "brainstorm": brainstorm,
        "current_phase": remaining[0] if remaining else None,
        "next_phases": remaining,
        "messages": [response],
    }


def _parse_brainstorm(content: str) -> BrainstormSession:
    """Parse brainstorm session from LLM output."""
    try:
        if "```json" in content:
            json_str = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            json_str = content.split("```")[1].split("```")[0].strip()
        else:
            start = content.index("{")
            end = content.rindex("}") + 1
            json_str = content[start:end]

        data = json.loads(json_str)
        return BrainstormSession(**data)
    except Exception as e:
        logger.warning("Failed to parse brainstorm output", error=str(e))
        return BrainstormSession(
            topic="Parsed from freeform response",
            summary=content[:2000],
        )
