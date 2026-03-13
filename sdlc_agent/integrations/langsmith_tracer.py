"""LangSmith tracing and observability integration."""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Generator

import structlog

from sdlc_agent.config import LangSmithConfig, get_settings

logger = structlog.get_logger()


def configure_langsmith(config: LangSmithConfig | None = None) -> bool:
    """Configure LangSmith environment variables for tracing.

    Returns True if LangSmith tracing is enabled and configured.
    """
    cfg = config or get_settings().langsmith
    if not cfg.enabled:
        logger.info("LangSmith tracing is disabled")
        return False

    if not cfg.api_key:
        logger.warning("LangSmith tracing enabled but no API key configured")
        return False

    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = cfg.api_key
    os.environ["LANGCHAIN_PROJECT"] = cfg.project
    os.environ["LANGCHAIN_ENDPOINT"] = cfg.endpoint

    logger.info(
        "LangSmith tracing configured",
        project=cfg.project,
        endpoint=cfg.endpoint,
    )
    return True


@contextmanager
def langsmith_trace(
    name: str,
    run_type: str = "chain",
    metadata: dict[str, Any] | None = None,
    tags: list[str] | None = None,
) -> Generator[Any, None, None]:
    """Context manager for creating LangSmith trace spans.

    Args:
        name: Name for this trace span.
        run_type: Type of run (chain, tool, llm, retriever).
        metadata: Additional metadata to attach.
        tags: Tags for filtering in LangSmith.
    """
    try:
        from langsmith import traceable
        from langsmith.run_trees import RunTree

        rt = RunTree(
            name=name,
            run_type=run_type,
            extra={"metadata": metadata or {}},
            tags=tags or [],
        )
        try:
            yield rt
            rt.end(outputs={"status": "success"})
        except Exception as e:
            rt.end(error=str(e))
            raise
        finally:
            rt.post()
    except ImportError:
        logger.debug("LangSmith not available, skipping trace", name=name)
        yield None


def create_langsmith_feedback(
    run_id: str,
    key: str,
    score: float | None = None,
    comment: str = "",
) -> None:
    """Submit feedback for a LangSmith run.

    Args:
        run_id: The LangSmith run ID to provide feedback for.
        key: Feedback key (e.g., 'quality', 'correctness', 'helpfulness').
        score: Numeric score (0.0 to 1.0).
        comment: Text comment.
    """
    try:
        from langsmith import Client

        client = Client()
        client.create_feedback(
            run_id=run_id,
            key=key,
            score=score,
            comment=comment,
        )
        logger.info("Submitted LangSmith feedback", run_id=run_id, key=key, score=score)
    except ImportError:
        logger.debug("LangSmith not available, skipping feedback")
    except Exception as e:
        logger.error("Failed to submit feedback", error=str(e))


def get_langsmith_dataset(dataset_name: str) -> list[dict]:
    """Retrieve examples from a LangSmith dataset for evaluation.

    Args:
        dataset_name: Name of the dataset in LangSmith.
    """
    try:
        from langsmith import Client

        client = Client()
        examples = list(client.list_examples(dataset_name=dataset_name))
        return [
            {
                "id": str(ex.id),
                "inputs": ex.inputs,
                "outputs": ex.outputs,
            }
            for ex in examples
        ]
    except ImportError:
        logger.debug("LangSmith not available")
        return []
    except Exception as e:
        logger.error("Failed to get dataset", error=str(e))
        return []
