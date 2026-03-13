"""Documentation generation node."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import SystemMessage

from sdlc_agent.models.schemas import DocumentationArtifact, SDLCPhase
from sdlc_agent.prompts.templates import DOCUMENTATION_SYSTEM
from sdlc_agent.state import SDLCState

logger = structlog.get_logger()


async def documentation_node(state: SDLCState, config: dict) -> dict:
    """Generate documentation from existing SDLC artifacts."""
    from sdlc_agent.nodes._llm import get_llm

    llm = get_llm(config)

    messages = [SystemMessage(content=DOCUMENTATION_SYSTEM)] + list(state.messages)

    # Include all available context
    context_parts = []
    if state.requirements:
        context_parts.append(
            f"Requirements: {state.requirements.title}\n"
            f"{json.dumps(state.requirements.model_dump(), indent=2, default=str)}"
        )
    if state.architecture:
        context_parts.append(
            f"Architecture: {state.architecture.title}\n"
            f"{json.dumps(state.architecture.model_dump(), indent=2)}"
        )
    if state.generated_code:
        context_parts.append(
            f"Generated Code ({len(state.generated_code)} files):\n"
            + "\n".join(f"- {gc.file_path}: {gc.description}" for gc in state.generated_code)
        )
    if state.code_review:
        context_parts.append(
            f"Code Review: quality={state.code_review.overall_quality}/10\n"
            f"{state.code_review.summary}"
        )

    if context_parts:
        messages.append(SystemMessage(content="Existing artifacts:\n\n" + "\n\n---\n\n".join(context_parts)))

    messages.append(
        SystemMessage(
            content=(
                "Generate appropriate documentation based on the available artifacts. "
                "Output a JSON array of documentation objects, each with keys: "
                "title, doc_type (api/technical_design/adr/runbook/changelog/onboarding), "
                "content (full Markdown), format (markdown)."
            )
        )
    )

    response = await llm.ainvoke(messages)

    docs = _parse_documentation(response.content)

    logger.info("Documentation complete", num_docs=len(docs))

    remaining = state.next_phases[1:] if len(state.next_phases) > 1 else []

    return {
        "documentation": docs,
        "current_phase": remaining[0] if remaining else None,
        "next_phases": remaining,
        "messages": [response],
    }


def _parse_documentation(content: str) -> list[DocumentationArtifact]:
    """Parse documentation artifacts from LLM output."""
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
    except Exception as e:
        logger.warning("Failed to parse documentation output", error=str(e))
        return [
            DocumentationArtifact(
                title="Generated Documentation",
                doc_type="technical_design",
                content=content,
            )
        ]
