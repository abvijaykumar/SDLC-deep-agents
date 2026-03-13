"""Implementation / code generation node."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import SystemMessage

from sdlc_agent.models.schemas import GeneratedCode, SDLCPhase
from sdlc_agent.prompts.templates import IMPLEMENTATION_SYSTEM
from sdlc_agent.state import SDLCState
from sdlc_agent.tools.file_tools import FILE_TOOLS

logger = structlog.get_logger()


async def implementation_node(state: SDLCState, config: dict) -> dict:
    """Generate production code from requirements and design."""
    from sdlc_agent.nodes._llm import get_llm_with_tools

    llm = get_llm_with_tools(FILE_TOOLS, config)

    messages = [SystemMessage(content=IMPLEMENTATION_SYSTEM)] + list(state.messages)

    # Include architecture context if available
    if state.architecture:
        arch_context = (
            f"Architecture design to implement:\n"
            f"Title: {state.architecture.title}\n"
            f"Style: {state.architecture.style}\n"
            f"Tech Stack: {json.dumps(state.architecture.tech_stack, indent=2)}\n"
            f"Components: {json.dumps(state.architecture.components, indent=2)}\n"
            f"API Endpoints: {json.dumps([e.model_dump() for e in state.architecture.api_endpoints], indent=2)}\n"
            f"Database Entities: {json.dumps([e.model_dump() for e in state.architecture.database_entities], indent=2)}"
        )
        messages.append(SystemMessage(content=arch_context))

    # Include requirements context
    if state.requirements:
        req_context = (
            f"Requirements:\n"
            f"{json.dumps([r.model_dump() for r in state.requirements.requirements], indent=2)}"
        )
        messages.append(SystemMessage(content=req_context))

    messages.append(
        SystemMessage(
            content=(
                "Generate complete, production-ready code files. For each file, output a JSON "
                "array of objects with keys: file_path, language, content, description. "
                "Use the file tools to write the generated code to disk. "
                "Generate complete implementations, not stubs or pseudocode."
            )
        )
    )

    # Use react agent for tool-based code generation
    from langgraph.prebuilt import create_react_agent

    agent = create_react_agent(llm, FILE_TOOLS)
    result = await agent.ainvoke({"messages": messages})

    final_message = result["messages"][-1]
    generated = _parse_generated_code(final_message.content)

    logger.info("Implementation complete", num_files=len(generated))

    remaining = state.next_phases[1:] if len(state.next_phases) > 1 else []

    return {
        "generated_code": generated,
        "current_phase": remaining[0] if remaining else None,
        "next_phases": remaining,
        "messages": [final_message],
    }


def _parse_generated_code(content: str) -> list[GeneratedCode]:
    """Parse generated code files from LLM output."""
    try:
        if "```json" in content:
            json_str = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            json_str = content.split("```")[1].split("```")[0].strip()
        else:
            start = content.index("[")
            end = content.rindex("]") + 1
            json_str = content[start:end]

        data = json.loads(json_str)
        if isinstance(data, list):
            return [GeneratedCode(**item) for item in data]
        return []
    except Exception:
        # If we can't parse structured output, create a single entry with raw content
        if content.strip():
            return [
                GeneratedCode(
                    file_path="generated_output.txt",
                    language="text",
                    content=content,
                    description="Raw generated output",
                )
            ]
        return []
