"""Code review node."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import SystemMessage

from sdlc_agent.models.schemas import CodeReviewReport, SDLCPhase
from sdlc_agent.prompts.templates import CODE_REVIEW_SYSTEM
from sdlc_agent.state import SDLCState
from sdlc_agent.tools.file_tools import FILE_TOOLS

logger = structlog.get_logger()


async def code_review_node(state: SDLCState, config: dict) -> dict:
    """Perform comprehensive code review on generated or existing code."""
    from sdlc_agent.nodes._llm import get_llm_with_tools

    llm = get_llm_with_tools(FILE_TOOLS, config)

    messages = [SystemMessage(content=CODE_REVIEW_SYSTEM)] + list(state.messages)

    # Include generated code context
    if state.generated_code:
        code_context = "Code to review:\n\n"
        for gc in state.generated_code:
            code_context += (
                f"--- {gc.file_path} ({gc.language}) ---\n"
                f"{gc.content}\n\n"
            )
        messages.append(SystemMessage(content=code_context))

    messages.append(
        SystemMessage(
            content=(
                "Perform a thorough code review. Output a JSON object with keys: "
                "summary, findings (list with file_path, line_range, severity, category, "
                "description, suggestion, code_snippet), overall_quality (0-10), "
                "approved (boolean), recommendations (list of strings). "
                "Use file tools to read additional code files if needed."
            )
        )
    )

    from langgraph.prebuilt import create_react_agent

    agent = create_react_agent(llm, FILE_TOOLS)
    result = await agent.ainvoke({"messages": messages})

    final_message = result["messages"][-1]
    review = _parse_review(final_message.content)

    logger.info(
        "Code review complete",
        quality=review.overall_quality,
        findings=len(review.findings),
        approved=review.approved,
    )

    remaining = state.next_phases[1:] if len(state.next_phases) > 1 else []

    return {
        "code_review": review,
        "current_phase": remaining[0] if remaining else None,
        "next_phases": remaining,
        "messages": [final_message],
    }


def _parse_review(content: str) -> CodeReviewReport:
    """Parse code review report from LLM output."""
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
        return CodeReviewReport(**data)
    except Exception as e:
        logger.warning("Failed to parse code review output", error=str(e))
        return CodeReviewReport(summary=content[:2000])
