"""Requirements engineering node - analysis, user stories, and Jira sync."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import AIMessage, SystemMessage

from sdlc_agent.models.schemas import (
    RequirementsDocument,
    SDLCPhase,
    UserStory,
)
from sdlc_agent.prompts.templates import REQUIREMENTS_SYSTEM
from sdlc_agent.state import SDLCState

logger = structlog.get_logger()


async def requirements_node(state: SDLCState, config: dict) -> dict:
    """Analyze requirements and generate user stories."""
    from sdlc_agent.nodes._llm import get_llm

    llm = get_llm(config)

    messages = [SystemMessage(content=REQUIREMENTS_SYSTEM)] + list(state.messages)

    # Include brainstorm context if available
    if state.brainstorm:
        context = (
            f"Previous brainstorming session on '{state.brainstorm.topic}':\n"
            f"Summary: {state.brainstorm.summary}\n"
            f"Top ideas: {json.dumps([i.model_dump() for i in state.brainstorm.ideas[:5]], indent=2)}"
        )
        messages.append(SystemMessage(content=context))

    messages.append(
        SystemMessage(
            content=(
                "Analyze the requirements and produce a structured JSON output with keys: "
                "title, requirements (list with id, title, description, type, priority, "
                "acceptance_criteria, dependencies), user_stories (list with id, epic, title, "
                "as_a, i_want, so_that, acceptance_criteria, story_points, priority, labels, tasks), "
                "and traceability_matrix (mapping requirement IDs to story IDs)."
            )
        )
    )

    response = await llm.ainvoke(messages)

    req_doc = _parse_requirements(response.content)

    logger.info(
        "Requirements analysis complete",
        title=req_doc.title,
        num_requirements=len(req_doc.requirements),
        num_stories=len(req_doc.user_stories),
    )

    remaining = state.next_phases[1:] if len(state.next_phases) > 1 else []

    return {
        "requirements": req_doc,
        "current_phase": remaining[0] if remaining else None,
        "next_phases": remaining,
        "messages": [response],
    }


async def jira_sync_node(state: SDLCState, config: dict) -> dict:
    """Sync requirements/user stories to Jira."""
    from sdlc_agent.integrations.jira_client import JiraClient

    if not state.requirements or not state.requirements.user_stories:
        return {
            "messages": [AIMessage(content="No user stories to sync to Jira.")],
        }

    try:
        client = JiraClient()

        # Create epic
        epic_key = client.create_epic(
            summary=state.requirements.title,
            description=f"Auto-generated epic for: {state.requirements.title}",
        )

        # Sync stories
        result = client.sync_user_stories(
            stories=state.requirements.user_stories,
            epic_key=epic_key,
        )

        summary = (
            f"Jira sync complete:\n"
            f"- Epic: {epic_key}\n"
            f"- Created: {len(result.created)} stories\n"
            f"- Errors: {len(result.errors)}"
        )
        if result.errors:
            summary += f"\n- Error details: {'; '.join(result.errors)}"

        logger.info("Jira sync complete", epic=epic_key, created=len(result.created))

        return {
            "jira_sync": result,
            "messages": [AIMessage(content=summary)],
        }
    except Exception as e:
        error_msg = f"Jira sync failed: {e}"
        logger.error(error_msg)
        return {
            "messages": [AIMessage(content=error_msg)],
        }


def _parse_requirements(content: str) -> RequirementsDocument:
    """Parse requirements document from LLM output."""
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
        return RequirementsDocument(**data)
    except Exception as e:
        logger.warning("Failed to parse requirements output", error=str(e))
        return RequirementsDocument(title="Requirements (parsed from freeform)")
