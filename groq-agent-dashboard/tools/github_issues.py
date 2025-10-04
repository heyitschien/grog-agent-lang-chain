"""GitHub issues summarization tool."""

from __future__ import annotations

import logging
import os
from typing import Optional

try:  # pragma: no cover - optional dependency loading
    from langchain_community.agent_toolkits.github.toolkit import GitHubToolkit
    from langchain_community.utilities.github import GitHubAPIWrapper
    from langchain_core.tools import BaseTool
except ImportError:  # pragma: no cover
    GitHubToolkit = None  # type: ignore
    GitHubAPIWrapper = None  # type: ignore
    BaseTool = None  # type: ignore


logger = logging.getLogger(__name__)

_ISSUE_TOOL_NAMES = {
    "Search issues and pull requests",
    "search_issues_and_pull_requests",
}


def _get_issue_search_tool(toolkit: "GitHubToolkit") -> Optional["BaseTool"]:
    for tool in toolkit.get_tools():
        if tool.name in _ISSUE_TOOL_NAMES:
            return tool
    return None


def load_github_tool() -> Optional["BaseTool"]:
    """Instantiate the GitHub issues search tool if GitHub credentials are available."""

    if GitHubToolkit is None or GitHubAPIWrapper is None:
        logger.warning("GitHub toolkit dependencies missing; skipping GitHub tool.")
        return None

    repo = os.getenv("GITHUB_REPOSITORY")
    if not repo:
        logger.warning("GITHUB_REPOSITORY not set; GitHub issues tool disabled.")
        return None

    try:
        api_wrapper = GitHubAPIWrapper(github_repository=repo)
    except Exception as exc:  # pragma: no cover - environment dependent
        logger.warning("GitHub API wrapper unavailable: %s", exc)
        return None

    toolkit = GitHubToolkit.from_github_api_wrapper(api_wrapper)
    tool = _get_issue_search_tool(toolkit)
    if not tool:
        logger.warning("GitHub issue search tool not found in toolkit; available tools: %s", [t.name for t in toolkit.get_tools()])
        return None

    tool.description = (
        tool.description
        or "Search and summarize GitHub issues and pull requests for a repository."
    )
    return tool
