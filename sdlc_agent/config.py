"""Configuration management for SDLC Deep Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class LLMConfig:
    """LLM provider configuration."""

    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    default_model: str = field(default_factory=lambda: os.getenv("DEFAULT_MODEL", "claude-sonnet-4-6"))
    temperature: float = field(default_factory=lambda: float(os.getenv("TEMPERATURE", "0.1")))
    max_iterations: int = field(default_factory=lambda: int(os.getenv("MAX_ITERATIONS", "50")))


@dataclass(frozen=True)
class LangSmithConfig:
    """LangSmith tracing configuration."""

    enabled: bool = field(default_factory=lambda: os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true")
    api_key: str = field(default_factory=lambda: os.getenv("LANGCHAIN_API_KEY", ""))
    project: str = field(default_factory=lambda: os.getenv("LANGCHAIN_PROJECT", "sdlc-deep-agent"))
    endpoint: str = field(
        default_factory=lambda: os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")
    )


@dataclass(frozen=True)
class JiraConfig:
    """Jira integration configuration."""

    server: str = field(default_factory=lambda: os.getenv("JIRA_SERVER", ""))
    email: str = field(default_factory=lambda: os.getenv("JIRA_EMAIL", ""))
    api_token: str = field(default_factory=lambda: os.getenv("JIRA_API_TOKEN", ""))
    project_key: str = field(default_factory=lambda: os.getenv("JIRA_PROJECT_KEY", ""))

    @property
    def is_configured(self) -> bool:
        return all([self.server, self.email, self.api_token, self.project_key])


@dataclass(frozen=True)
class GitHubConfig:
    """GitHub integration configuration."""

    token: str = field(default_factory=lambda: os.getenv("GITHUB_TOKEN", ""))
    repo: str = field(default_factory=lambda: os.getenv("GITHUB_REPO", ""))

    @property
    def is_configured(self) -> bool:
        return all([self.token, self.repo])


@dataclass(frozen=True)
class Settings:
    """Root configuration aggregating all sub-configs."""

    llm: LLMConfig = field(default_factory=LLMConfig)
    langsmith: LangSmithConfig = field(default_factory=LangSmithConfig)
    jira: JiraConfig = field(default_factory=JiraConfig)
    github: GitHubConfig = field(default_factory=GitHubConfig)
    workspace: Path = field(default_factory=lambda: Path(os.getenv("WORKSPACE_DIR", ".")))


def get_settings() -> Settings:
    """Create and return the application settings."""
    return Settings()
