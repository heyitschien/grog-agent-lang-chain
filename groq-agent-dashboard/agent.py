"""Agent orchestration utilities for the Groq Agentic Insight Dashboard."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Mapping, Optional

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage
from langchain_core.tools import BaseTool
from langchain_groq import ChatGroq
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.prebuilt import create_react_agent

PACKAGE_DIR = Path(__file__).resolve().parent

try:  # pragma: no cover - support script execution
    from .observability import configure_tracing
except ImportError:  # pragma: no cover
    if str(PACKAGE_DIR) not in sys.path:
        sys.path.insert(0, str(PACKAGE_DIR))
    from observability import configure_tracing  # type: ignore


load_dotenv(PACKAGE_DIR / ".env", override=False)
load_dotenv(PACKAGE_DIR / ".env.local", override=False)
load_dotenv(override=False)


DEFAULT_MODEL = "llama-3.1-8b-instant"


@dataclass
class AgentConfig:
    """Configuration for building and running the Groq agent."""

    model: str = DEFAULT_MODEL
    temperature: float = 0.3
    tracing_enabled: bool = bool(os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true")


def _init_model(config: AgentConfig) -> ChatGroq:
    """Instantiate the Groq chat model with desired parameters."""

    return ChatGroq(
        model=config.model,
        temperature=config.temperature,
    )


def build_agent(
    *,
    tools: Optional[Iterable[BaseTool]] = None,
    memory: Optional[BaseCheckpointSaver] = None,
    config: Optional[AgentConfig] = None,
):
    """Create a LangGraph ReAct agent executor configured for Groq.

    Parameters
    ----------
    tools: optional iterable of BaseTool
        Tools the agent can call during reasoning.
    memory: optional BaseCheckpointSaver
        Checkpointer used to persist conversational state. If omitted, the
        agent executes without memory.
    config: optional AgentConfig
        Overrides default model parameters or tracing preferences.
    """

    config = config or AgentConfig()
    model = _init_model(config)

    if config.tracing_enabled:
        configure_tracing()

    agent_executor = create_react_agent(
        model,
        tools=list(tools or []),
        checkpointer=memory,
    )

    return agent_executor


def invoke_agent(
    agent_executor,
    messages: List[Mapping[str, str]],
    config: Optional[Mapping[str, Mapping[str, str]]] = None,
) -> Mapping[str, List[BaseMessage]]:
    """Blocking invocation helper for synchronous workflows."""

    config = config or {}
    return agent_executor.invoke({"messages": messages}, config)


def stream_agent(
    agent_executor,
    messages: List[Mapping[str, str]],
    *,
    config: Optional[Mapping[str, Mapping[str, str]]] = None,
    stream_mode: str = "values",
):
    """Yield streaming steps from the agent for UI consumption."""

    config = config or {}
    yield from agent_executor.stream({"messages": messages}, config, stream_mode=stream_mode)


def _smoke_test() -> None:
    """Run a simple invocation to validate Groq connectivity."""

    agent = build_agent()
    response = invoke_agent(
        agent,
        messages=[{"role": "user", "content": "Say hello from the Groq agent."}],
        config={"configurable": {"thread_id": "smoke"}},
    )
    print(json.dumps(response.get("messages")[-1].model_dump(), indent=2))


if __name__ == "__main__":  # pragma: no cover - manual smoke test
    _smoke_test()
