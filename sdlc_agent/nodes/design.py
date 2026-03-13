"""Design and architecture node."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import SystemMessage

from sdlc_agent.models.schemas import ArchitectureDesign, SDLCPhase
from sdlc_agent.prompts.templates import DESIGN_SYSTEM
from sdlc_agent.state import SDLCState
from sdlc_agent.tools.architecture_tools import ARCHITECTURE_TOOLS

logger = structlog.get_logger()


async def design_node(state: SDLCState, config: dict) -> dict:
    """Generate system architecture and design artifacts."""
    from sdlc_agent.nodes._llm import get_llm_with_tools

    llm = get_llm_with_tools(ARCHITECTURE_TOOLS, config)

    messages = [SystemMessage(content=DESIGN_SYSTEM)] + list(state.messages)

    # Include requirements context if available
    if state.requirements:
        req_context = (
            f"Requirements to design for:\n"
            f"Title: {state.requirements.title}\n"
            f"Requirements: {json.dumps([r.model_dump() for r in state.requirements.requirements], indent=2)}\n"
            f"User Stories: {json.dumps([s.model_dump() for s in state.requirements.user_stories], indent=2)}"
        )
        messages.append(SystemMessage(content=req_context))

    messages.append(
        SystemMessage(
            content=(
                "Create a comprehensive architecture design. Output a JSON object with keys: "
                "title, style, components, api_endpoints, database_entities, diagrams "
                "(with Mermaid code), tech_stack, trade_offs, and adrs. "
                "Use the architecture tools to generate Mermaid diagrams, OpenAPI specs, and ERDs."
            )
        )
    )

    # Use agent executor pattern for tool use
    from langgraph.prebuilt import create_react_agent

    agent = create_react_agent(llm, ARCHITECTURE_TOOLS)
    result = await agent.ainvoke({"messages": messages})

    # Extract the final response
    final_message = result["messages"][-1]
    architecture = _parse_architecture(final_message.content)

    logger.info(
        "Design complete",
        title=architecture.title,
        style=architecture.style,
        num_components=len(architecture.components),
    )

    remaining = state.next_phases[1:] if len(state.next_phases) > 1 else []

    return {
        "architecture": architecture,
        "current_phase": remaining[0] if remaining else None,
        "next_phases": remaining,
        "messages": [final_message],
    }


def _parse_architecture(content: str) -> ArchitectureDesign:
    """Parse architecture design from LLM output."""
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
        return ArchitectureDesign(**data)
    except Exception as e:
        logger.warning("Failed to parse architecture output", error=str(e))
        return ArchitectureDesign(title="Architecture (parsed from freeform)")
