"""Observability utilities for the Groq Agentic Insight Dashboard."""

import os
from typing import Optional


def configure_tracing(default_project: Optional[str] = None) -> None:
    """Configure LangSmith tracing if the necessary environment variables exist.

    Parameters
    ----------
    default_project: optional str
        Project name fallback if ``LANGCHAIN_PROJECT`` is not defined.
    """

    if os.getenv("LANGCHAIN_TRACING_V2", "false").lower() != "true":
        return

    if "LANGCHAIN_API_KEY" not in os.environ:
        raise EnvironmentError(
            "LANGCHAIN_TRACING_V2 is true but LANGCHAIN_API_KEY is not set."
        )

    project = os.getenv("LANGCHAIN_PROJECT", default_project)
    if project:
        os.environ.setdefault("LANGCHAIN_PROJECT", project)
