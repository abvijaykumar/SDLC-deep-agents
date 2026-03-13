"""Tests for LangGraph state definitions."""

import pytest

from sdlc_agent.models.schemas import SDLCPhase
from sdlc_agent.state import RouterDecision, SDLCState


class TestSDLCState:
    def test_default_state(self):
        state = SDLCState(messages=[])
        assert state.current_phase is None
        assert state.next_phases == []
        assert state.iteration_count == 0
        assert state.is_complete is False
        assert state.generated_code == []
        assert state.test_cases == []

    def test_state_with_phase(self):
        state = SDLCState(
            messages=[],
            current_phase=SDLCPhase.REQUIREMENTS,
            task_description="Build a login system",
        )
        assert state.current_phase == SDLCPhase.REQUIREMENTS
        assert state.task_description == "Build a login system"


class TestRouterDecision:
    def test_router_decision(self):
        decision = RouterDecision(
            reasoning="User wants to build a new feature",
            phases=[SDLCPhase.REQUIREMENTS, SDLCPhase.DESIGN, SDLCPhase.IMPLEMENTATION],
            parallel=False,
        )
        assert len(decision.phases) == 3
        assert decision.phases[0] == SDLCPhase.REQUIREMENTS
        assert decision.parallel is False

    def test_router_decision_parallel(self):
        decision = RouterDecision(
            reasoning="Documentation and testing can run in parallel",
            phases=[SDLCPhase.TESTING, SDLCPhase.DOCUMENTATION],
            parallel=True,
        )
        assert decision.parallel is True
