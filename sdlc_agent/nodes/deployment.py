"""Deployment planning node."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import SystemMessage

from sdlc_agent.models.schemas import DocumentationArtifact, SDLCPhase
from sdlc_agent.prompts.templates import DEPLOYMENT_SYSTEM
from sdlc_agent.state import SDLCState

logger = structlog.get_logger()


async def deployment_node(state: SDLCState, config: dict) -> dict:
    """Generate deployment plans and operational procedures."""
    from sdlc_agent.nodes._llm import get_llm

    llm = get_llm(config)

    messages = [SystemMessage(content=DEPLOYMENT_SYSTEM)] + list(state.messages)

    # Include architecture and code context
    context_parts = []
    if state.architecture:
        context_parts.append(
            f"Architecture: {state.architecture.title} ({state.architecture.style})\n"
            f"Tech Stack: {json.dumps(state.architecture.tech_stack, indent=2)}"
        )
    if state.generated_code:
        context_parts.append(
            f"Generated Code: {len(state.generated_code)} files\n"
            + "\n".join(f"- {gc.file_path}" for gc in state.generated_code)
        )

    if context_parts:
        messages.append(SystemMessage(content="Context:\n\n" + "\n\n".join(context_parts)))

    messages.append(
        SystemMessage(
            content=(
                "Create a comprehensive deployment plan. Output a JSON array of documents, "
                "each with keys: title, doc_type ('runbook'), content (full Markdown), format. "
                "Include: deployment checklist, rollback procedure, environment configs, "
                "monitoring setup, and verification steps."
            )
        )
    )

    response = await llm.ainvoke(messages)

    docs = _parse_deployment_docs(response.content)

    logger.info("Deployment planning complete", num_docs=len(docs))

    remaining = state.next_phases[1:] if len(state.next_phases) > 1 else []

    return {
        "documentation": docs,
        "current_phase": remaining[0] if remaining else None,
        "next_phases": remaining,
        "messages": [response],
    }


def _parse_deployment_docs(content: str) -> list[DocumentationArtifact]:
    """Parse deployment documents from LLM output."""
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
            return [DocumentationArtifact(**item) for item in data]
        return [DocumentationArtifact(**data)]
    except Exception:
        return [
            DocumentationArtifact(
                title="Deployment Plan",
                doc_type="runbook",
                content=content,
            )
        ]
