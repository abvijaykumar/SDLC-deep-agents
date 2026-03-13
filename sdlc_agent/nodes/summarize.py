"""Summarization node - produces final output from all SDLC artifacts."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import AIMessage, SystemMessage

from sdlc_agent.state import SDLCState

logger = structlog.get_logger()

SUMMARIZE_SYSTEM = """You are the SDLC Deep Agent summarizer. Your role is to produce a clear,
comprehensive summary of all artifacts generated during this SDLC session.

Structure your summary with these sections (only include sections with artifacts):
1. **Session Overview** - What was requested and what was accomplished
2. **Brainstorming Results** - Key ideas and decisions
3. **Requirements** - Requirements and user stories created
4. **Architecture & Design** - System design decisions and diagrams
5. **Implementation** - Code files generated
6. **Code Review** - Review findings and quality assessment
7. **Testing** - Test cases and test code generated
8. **Documentation** - Documents produced
9. **Jira Integration** - Issues created/updated
10. **Next Steps** - Recommended follow-up actions

Be concise but thorough. Use Markdown formatting."""


async def summarize_node(state: SDLCState, config: dict) -> dict:
    """Produce a final summary of all SDLC artifacts."""
    from sdlc_agent.nodes._llm import get_llm

    llm = get_llm(config)

    # Build comprehensive context
    context = _build_full_context(state)

    messages = [
        SystemMessage(content=SUMMARIZE_SYSTEM),
        SystemMessage(content=f"Session artifacts:\n\n{context}"),
    ]

    response = await llm.ainvoke(messages)

    logger.info("Session summarized")

    return {
        "is_complete": True,
        "messages": [response],
    }


def _build_full_context(state: SDLCState) -> str:
    """Build a full context string from all state artifacts."""
    parts = []

    if state.brainstorm:
        parts.append(
            f"## Brainstorm\n"
            f"Topic: {state.brainstorm.topic}\n"
            f"Method: {state.brainstorm.method}\n"
            f"Ideas: {len(state.brainstorm.ideas)}\n"
            f"Summary: {state.brainstorm.summary}"
        )

    if state.requirements:
        parts.append(
            f"## Requirements\n"
            f"Title: {state.requirements.title}\n"
            f"Requirements: {len(state.requirements.requirements)}\n"
            f"User Stories: {len(state.requirements.user_stories)}\n"
            f"Stories: {json.dumps([s.model_dump() for s in state.requirements.user_stories[:10]], indent=2, default=str)}"
        )

    if state.architecture:
        parts.append(
            f"## Architecture\n"
            f"Title: {state.architecture.title}\n"
            f"Style: {state.architecture.style}\n"
            f"Components: {len(state.architecture.components)}\n"
            f"Tech Stack: {json.dumps(state.architecture.tech_stack, indent=2)}"
        )

    if state.generated_code:
        parts.append(
            f"## Generated Code\n"
            f"Files: {len(state.generated_code)}\n"
            + "\n".join(f"- {gc.file_path} ({gc.language}): {gc.description}" for gc in state.generated_code)
        )

    if state.code_review:
        parts.append(
            f"## Code Review\n"
            f"Quality: {state.code_review.overall_quality}/10\n"
            f"Approved: {state.code_review.approved}\n"
            f"Findings: {len(state.code_review.findings)}\n"
            f"Summary: {state.code_review.summary}"
        )

    if state.test_cases:
        parts.append(
            f"## Test Cases\n"
            f"Count: {len(state.test_cases)}\n"
            + "\n".join(f"- {tc.id}: {tc.title} ({tc.test_type.value})" for tc in state.test_cases[:20])
        )

    if state.generated_tests:
        parts.append(
            f"## Generated Tests\n"
            f"Files: {len(state.generated_tests)}\n"
            + "\n".join(f"- {gt.file_path} ({gt.framework})" for gt in state.generated_tests)
        )

    if state.quality_report:
        parts.append(
            f"## Quality Report\n"
            f"Coverage: {state.quality_report.test_coverage}%\n"
            f"Gate Passed: {state.quality_report.quality_gate_passed}\n"
            f"Summary: {state.quality_report.summary}"
        )

    if state.documentation:
        parts.append(
            f"## Documentation\n"
            f"Documents: {len(state.documentation)}\n"
            + "\n".join(f"- {d.title} ({d.doc_type})" for d in state.documentation)
        )

    if state.jira_sync:
        parts.append(
            f"## Jira Sync\n"
            f"Created: {len(state.jira_sync.created)}\n"
            f"Updated: {len(state.jira_sync.updated)}\n"
            f"Errors: {len(state.jira_sync.errors)}"
        )

    return "\n\n---\n\n".join(parts) if parts else "No artifacts generated."
