"""Tests for integration clients."""

import pytest

from sdlc_agent.config import JiraConfig, GitHubConfig
from sdlc_agent.integrations.jira_client import JiraClient
from sdlc_agent.integrations.github_client import GitHubClient
from sdlc_agent.integrations.langsmith_tracer import configure_langsmith, langsmith_trace
from sdlc_agent.config import LangSmithConfig


class TestJiraClient:
    def test_unconfigured_raises_error(self):
        config = JiraConfig(server="", email="", api_token="", project_key="")
        client = JiraClient(config=config)
        with pytest.raises(RuntimeError, match="not configured"):
            _ = client.client

    def test_is_configured_check(self):
        config = JiraConfig(
            server="https://test.atlassian.net",
            email="test@test.com",
            api_token="token",
            project_key="TEST",
        )
        assert config.is_configured is True

        empty_config = JiraConfig()
        assert empty_config.is_configured is False


class TestGitHubClient:
    def test_unconfigured_raises_error(self):
        config = GitHubConfig(token="", repo="")
        client = GitHubClient(config=config)
        with pytest.raises(RuntimeError, match="not configured"):
            _ = client.repo

    def test_is_configured_check(self):
        config = GitHubConfig(token="ghp_test", repo="org/repo")
        assert config.is_configured is True


class TestLangSmithTracer:
    def test_configure_disabled(self):
        config = LangSmithConfig(enabled=False)
        result = configure_langsmith(config)
        assert result is False

    def test_configure_no_api_key(self):
        config = LangSmithConfig(enabled=True, api_key="")
        result = configure_langsmith(config)
        assert result is False

    @pytest.mark.asyncio
    async def test_langsmith_trace_context_manager(self):
        """Test that trace context manager works even without LangSmith installed."""
        with langsmith_trace("test_trace", metadata={"test": True}) as rt:
            pass  # Should not raise even if LangSmith is not fully configured
