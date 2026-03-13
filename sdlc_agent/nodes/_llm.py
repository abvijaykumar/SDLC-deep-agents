"""Shared LLM initialization for all nodes."""

from __future__ import annotations

from functools import lru_cache

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel

from sdlc_agent.config import get_settings


def get_llm(config: dict | None = None, temperature: float | None = None) -> BaseChatModel:
    """Get the configured LLM instance.

    Args:
        config: Optional LangGraph config dict with configurable overrides.
        temperature: Override temperature. Defaults to settings value.
    """
    settings = get_settings()

    # Allow overrides from LangGraph configurable
    configurable = (config or {}).get("configurable", {})
    model = configurable.get("model", settings.llm.default_model)
    temp = temperature if temperature is not None else settings.llm.temperature

    return ChatAnthropic(
        model=model,
        temperature=temp,
        max_tokens=8192,
        anthropic_api_key=settings.llm.anthropic_api_key,
    )


def get_llm_with_tools(tools: list, config: dict | None = None) -> BaseChatModel:
    """Get LLM instance bound with tools.

    Args:
        tools: List of LangChain tools to bind.
        config: Optional LangGraph config dict.
    """
    llm = get_llm(config)
    return llm.bind_tools(tools)
