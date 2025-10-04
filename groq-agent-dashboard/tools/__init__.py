"""Tool adapters for the Groq Agentic Insight Dashboard."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import List

from langchain_core.tools import BaseTool

from .github_issues import load_github_tool
from .python_repl import load_python_repl_tool
from .web_search import load_tavily_search_tool

logger = logging.getLogger(__name__)


@dataclass
class ToolConfig:
    """Configuration flags for enabling/disabling individual tools."""

    enable_search: bool = True
    enable_python_repl: bool = True
    enable_github_issues: bool = True


def get_tools(config: ToolConfig | None = None) -> List[BaseTool]:
    """Create the list of agent tools based on the provided configuration."""

    config = config or ToolConfig()
    tools: List[BaseTool] = []

    if config.enable_search:
        tool = load_tavily_search_tool()
        if tool:
            tools.append(tool)
        else:
            logger.warning("Tavily search tool not configured; skipping.")

    if config.enable_python_repl:
        tool = load_python_repl_tool()
        if tool:
            tools.append(tool)
        else:
            logger.warning("Python REPL tool unavailable; skipping.")

    if config.enable_github_issues:
        tool = load_github_tool()
        if tool:
            tools.append(tool)
        else:
            logger.warning("GitHub issues tool unavailable; skipping.")

    return tools


__all__ = ["ToolConfig", "get_tools"]
