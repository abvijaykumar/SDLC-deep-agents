"""Testing and quality validation node."""

from __future__ import annotations

import json

import structlog
from langchain_core.messages import SystemMessage

from sdlc_agent.models.schemas import (
    GeneratedTest,
    QualityReport,
    SDLCPhase,
    TestCase,
)
from sdlc_agent.prompts.templates import TESTING_SYSTEM
from sdlc_agent.state import SDLCState
from sdlc_agent.tools.file_tools import FILE_TOOLS

logger = structlog.get_logger()


async def testing_node(state: SDLCState, config: dict) -> dict:
    """Generate tests, test cases, and validate quality."""
    from sdlc_agent.nodes._llm import get_llm_with_tools

    llm = get_llm_with_tools(FILE_TOOLS, config)

    messages = [SystemMessage(content=TESTING_SYSTEM)] + list(state.messages)

    # Include code context
    if state.generated_code:
        code_context = "Code to test:\n\n"
        for gc in state.generated_code:
            code_context += f"--- {gc.file_path} ({gc.language}) ---\n{gc.content}\n\n"
        messages.append(SystemMessage(content=code_context))

    # Include requirements for traceability
    if state.requirements:
        req_context = (
            f"Requirements for traceability:\n"
            f"{json.dumps([r.model_dump() for r in state.requirements.requirements], indent=2)}"
        )
        messages.append(SystemMessage(content=req_context))

    messages.append(
        SystemMessage(
            content=(
                "Generate comprehensive tests. Output a JSON object with keys:\n"
                "- test_cases: array of {id, title, test_type, preconditions, steps, "
                "expected_result, priority, linked_requirement}\n"
                "- generated_tests: array of {file_path, language, framework, content, "
                "test_type, coverage_targets}\n"
                "- quality_report: {summary, test_coverage, requirements_covered, "
                "requirements_uncovered, quality_gate_passed, findings}\n"
                "Use file tools to write test files to disk."
            )
        )
    )

    from langgraph.prebuilt import create_react_agent

    agent = create_react_agent(llm, FILE_TOOLS)
    result = await agent.ainvoke({"messages": messages})

    final_message = result["messages"][-1]
    test_cases, generated_tests, quality_report = _parse_testing_output(final_message.content)

    logger.info(
        "Testing complete",
        test_cases=len(test_cases),
        generated_tests=len(generated_tests),
        quality_gate=quality_report.quality_gate_passed if quality_report else None,
    )

    remaining = state.next_phases[1:] if len(state.next_phases) > 1 else []

    return {
        "test_cases": test_cases,
        "generated_tests": generated_tests,
        "quality_report": quality_report,
        "current_phase": remaining[0] if remaining else None,
        "next_phases": remaining,
        "messages": [final_message],
    }


def _parse_testing_output(
    content: str,
) -> tuple[list[TestCase], list[GeneratedTest], QualityReport | None]:
    """Parse testing artifacts from LLM output."""
    test_cases: list[TestCase] = []
    generated_tests: list[GeneratedTest] = []
    quality_report: QualityReport | None = None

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

        for tc in data.get("test_cases", []):
            test_cases.append(TestCase(**tc))

        for gt in data.get("generated_tests", []):
            generated_tests.append(GeneratedTest(**gt))

        if "quality_report" in data:
            quality_report = QualityReport(**data["quality_report"])

    except Exception as e:
        logger.warning("Failed to parse testing output", error=str(e))
        quality_report = QualityReport(summary=f"Parsing failed: {e}")

    return test_cases, generated_tests, quality_report
