"""Tests for the LangGraph orchestrator."""

import pytest

from sdlc_agent.models.schemas import SDLCPhase
from sdlc_agent.nodes.orchestrator import _parse_decision, route_to_phase
from sdlc_agent.state import SDLCState


class TestRouteToPhase:
    def test_route_to_ideation(self):
        state = SDLCState(
            messages=[],
            next_phases=[SDLCPhase.IDEATION],
        )
        assert route_to_phase(state) == "ideation"

    def test_route_to_requirements(self):
        state = SDLCState(
            messages=[],
            next_phases=[SDLCPhase.REQUIREMENTS],
        )
        assert route_to_phase(state) == "requirements"

    def test_route_to_design(self):
        state = SDLCState(
            messages=[],
            next_phases=[SDLCPhase.DESIGN],
        )
        assert route_to_phase(state) == "design"

    def test_route_to_implementation(self):
        state = SDLCState(
            messages=[],
            next_phases=[SDLCPhase.IMPLEMENTATION],
        )
        assert route_to_phase(state) == "implementation"

    def test_route_to_summarize_when_complete(self):
        state = SDLCState(
            messages=[],
            is_complete=True,
            next_phases=[SDLCPhase.DESIGN],
        )
        assert route_to_phase(state) == "summarize"

    def test_route_to_summarize_max_iterations(self):
        state = SDLCState(
            messages=[],
            iteration_count=50,
            max_iterations=50,
            next_phases=[SDLCPhase.DESIGN],
        )
        assert route_to_phase(state) == "summarize"

    def test_route_to_summarize_no_phases(self):
        state = SDLCState(
            messages=[],
            next_phases=[],
        )
        assert route_to_phase(state) == "summarize"


class TestParseDecision:
    def test_parse_json_decision(self):
        content = '{"reasoning": "Need requirements first", "phases": ["requirements", "design"], "parallel": false}'
        decision = _parse_decision(content)
        assert len(decision.phases) == 2
        assert decision.phases[0] == SDLCPhase.REQUIREMENTS
        assert decision.phases[1] == SDLCPhase.DESIGN
        assert decision.parallel is False

    def test_parse_markdown_json(self):
        content = """Here is my analysis:

```json
{
    "reasoning": "Start with ideation",
    "phases": ["ideation"],
    "parallel": false
}
```
"""
        decision = _parse_decision(content)
        assert decision.phases[0] == SDLCPhase.IDEATION

    def test_parse_fallback_on_invalid(self):
        content = "This is not JSON at all"
        decision = _parse_decision(content)
        # Should default to requirements
        assert decision.phases == [SDLCPhase.REQUIREMENTS]

    def test_parse_ignores_unknown_phases(self):
        content = '{"reasoning": "test", "phases": ["requirements", "unknown_phase"], "parallel": false}'
        decision = _parse_decision(content)
        assert len(decision.phases) == 1
        assert decision.phases[0] == SDLCPhase.REQUIREMENTS


class TestGraphBuild:
    def test_graph_compiles(self):
        """Test that the graph can be compiled without errors."""
        from sdlc_agent.graph import build_sdlc_graph

        graph = build_sdlc_graph()
        assert graph is not None
