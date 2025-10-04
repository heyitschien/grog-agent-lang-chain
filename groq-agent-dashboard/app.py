"""Streamlit entrypoint for the Groq Agentic Insight Dashboard."""

from __future__ import annotations

import asyncio
import base64
import json
import sys
from contextlib import suppress
from pathlib import Path
from typing import Any, Dict, List, Optional

import streamlit as st
from langchain_core.messages import BaseMessage

try:  # pragma: no cover - fallback for script execution
    from .agent import AgentConfig, build_agent, invoke_agent, stream_agent
    from .memory import MemoryConfig, get_memory
    from .tools import ToolConfig, get_tools
except ImportError:  # pragma: no cover - executed when run as script
    CURRENT_DIR = Path(__file__).resolve().parent
    if str(CURRENT_DIR) not in sys.path:
        sys.path.insert(0, str(CURRENT_DIR))
    from agent import AgentConfig, build_agent, invoke_agent, stream_agent  # type: ignore
    from memory import MemoryConfig, get_memory  # type: ignore
    from tools import ToolConfig, get_tools  # type: ignore


st.set_page_config(page_title="Groq Agentic Insight Dashboard", layout="wide")


def _init_session_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages: List[Dict[str, str]] = []
    if "tool_logs" not in st.session_state:
        st.session_state.tool_logs: List[str] = []
    if "analytics_tables" not in st.session_state:
        st.session_state.analytics_tables: List[Dict[str, Any]] = []
    if "analytics_figures" not in st.session_state:
        st.session_state.analytics_figures: List[Dict[str, Any]] = []


def _reset_session() -> None:
    st.session_state.messages = []
    st.session_state.tool_logs = []
    st.session_state.analytics_tables = []
    st.session_state.analytics_figures = []


def _sidebar_controls() -> tuple[ToolConfig, MemoryConfig, bool]:
    st.sidebar.header("Configuration")
    use_search = st.sidebar.checkbox("Enable Tavily search", value=True)
    use_python = st.sidebar.checkbox("Enable Python REPL", value=True)
    use_github = st.sidebar.checkbox("Enable GitHub issues", value=True)

    memory_mode = st.sidebar.selectbox("Memory backend", ["memory", "sqlite"], index=0)
    reset_memory = st.sidebar.checkbox("Reset memory store", value=False)

    streaming_mode = st.sidebar.radio("Streaming mode", ["sync", "async"], index=0)

    st.sidebar.button("Reset conversation", on_click=_reset_session)

    tool_config = ToolConfig(
        enable_search=use_search,
        enable_python_repl=use_python,
        enable_github_issues=use_github,
    )
    memory_config = MemoryConfig(mode=memory_mode, reset=reset_memory)
    is_async = streaming_mode == "async"

    return tool_config, memory_config, is_async


def _display_messages(messages: List[Dict[str, str]]) -> None:
    chat_container = st.container()
    with chat_container:
        for message in messages:
            if message["role"] == "user":
                st.markdown(f"**You:** {message['content']}")
            else:
                st.markdown(f"**Agent:** {message['content']}")


def _append_tool_log(entry: str) -> None:
    st.session_state.tool_logs.append(entry)


def _render_tool_logs() -> None:
    with st.expander("Tool activity", expanded=False):
        for log in st.session_state.tool_logs:
            st.code(log, language="json")


def _decode_tool_content(message: BaseMessage) -> Optional[str]:
    content = getattr(message, "content", None)
    if not content:
        return None
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts: List[str] = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                text_parts.append(str(part.get("text", "")))
        return "\n".join(filter(None, text_parts)) or None
    return None


def _store_python_repl_payload(payload: Dict[str, Any]) -> None:
    artifacts = payload.get("artifacts", {})
    tables = artifacts.get("dataframes", []) + artifacts.get("arrays", [])
    for artifact in tables:
        st.session_state.analytics_tables.append(
            {
                "artifact": artifact,
                "stdout": payload.get("stdout"),
                "result_text": payload.get("result_text"),
                "error": payload.get("error"),
            }
        )

    for figure in artifacts.get("figures", []):
        st.session_state.analytics_figures.append(
            {
                "figure": figure,
                "stdout": payload.get("stdout"),
                "result_text": payload.get("result_text"),
                "error": payload.get("error"),
            }
        )


def _process_tool_message(message: BaseMessage) -> None:
    content = _decode_tool_content(message)
    if not content:
        return

    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return

    if payload.get("tool") != "python_repl":
        return

    _store_python_repl_payload(payload)


def _render_analytics_outputs() -> None:
    st.subheader("Analytics Artifacts")

    if not st.session_state.analytics_tables and not st.session_state.analytics_figures:
        st.caption("No analytics artifacts yet.")
        return

    if st.session_state.analytics_tables:
        st.markdown("**Tabular Data**")
        for idx, table in enumerate(st.session_state.analytics_tables, start=1):
            artifact = table["artifact"]
            label = artifact.get("type", "table")
            st.markdown(f"**Table {idx}** — {label}")
            dataframe_rendered = False

            if artifact.get("type") in {"pandas.DataFrame", "pandas.Series"}:
                try:
                    import pandas as pd  # type: ignore

                    df = pd.read_json(artifact["data"], orient=artifact.get("orient", "split"))
                    st.dataframe(df)
                    dataframe_rendered = True
                except Exception:
                    st.warning("Unable to render pandas object; displaying raw JSON.")

            if artifact.get("type") == "numpy.ndarray" and not dataframe_rendered:
                try:
                    import pandas as pd  # type: ignore

                    df = pd.DataFrame(artifact.get("data"))
                    st.dataframe(df)
                    dataframe_rendered = True
                except Exception:
                    st.json(artifact)

            if not dataframe_rendered:
                st.json(artifact)

            if table.get("stdout"):
                st.caption(f"stdout: {table['stdout']}")
            if table.get("result_text"):
                st.caption(f"result: {table['result_text']}")
            if table.get("error"):
                st.error(table["error"])

    if st.session_state.analytics_figures:
        st.markdown("**Figures**")
        for idx, figure_entry in enumerate(st.session_state.analytics_figures, start=1):
            artifact = figure_entry["figure"]
            caption_parts = [f"Figure {idx}"]
            if figure_entry.get("result_text"):
                caption_parts.append(figure_entry["result_text"])
            caption = " — ".join(caption_parts)

            try:
                image_bytes = base64.b64decode(artifact["base64"])
                st.image(image_bytes, caption=caption, use_column_width=True)
            except Exception:
                st.warning("Unable to render figure; displaying metadata.")
                st.json(artifact)

            if figure_entry.get("stdout"):
                st.caption(f"stdout: {figure_entry['stdout']}")
            if figure_entry.get("error"):
                st.error(figure_entry["error"])


def _run_sync(agent_executor, prompt: str, config: Dict) -> List[BaseMessage]:
    st.session_state.messages.append({"role": "user", "content": prompt})

    placeholder = st.empty()
    tool_log_buffer: List[str] = []
    for step in stream_agent(agent_executor, st.session_state.messages, config=config, stream_mode="values"):
        latest: BaseMessage = step["messages"][-1]
        if latest.type == "ai":
            placeholder.markdown(f"**Agent (draft):** {latest.content}")
        elif latest.type == "tool":
            tool_log_buffer.append(json.dumps(latest.model_dump(), indent=2, ensure_ascii=False))
            _process_tool_message(latest)

    final_result = invoke_agent(agent_executor, st.session_state.messages, config=config)
    final_message = final_result["messages"][-1]
    st.session_state.messages.append({"role": "assistant", "content": final_message.content})
    for log in tool_log_buffer:
        _append_tool_log(log)
    placeholder.empty()
    return final_result["messages"]


async def _run_async(agent_executor, prompt: str, config: Dict) -> List[BaseMessage]:
    st.session_state.messages.append({"role": "user", "content": prompt})
    placeholder = st.empty()
    tool_log_buffer: List[str] = []

    async for step in agent_executor.astream(
        {"messages": st.session_state.messages},
        config,
        stream_mode="messages",
    ):
        latest = step["messages"][-1]
        if latest.type == "ai":
            placeholder.markdown(f"**Agent (draft):** {latest.content}")
        elif latest.type == "tool":
            tool_log_buffer.append(str(latest.model_dump()))

    final_result = invoke_agent(agent_executor, st.session_state.messages, config=config)
    final_message = final_result["messages"][-1]
    st.session_state.messages.append({"role": "assistant", "content": final_message.content})
    for log in tool_log_buffer:
        _append_tool_log(log)
    placeholder.empty()
    return final_result["messages"]


def main() -> None:
    """Render the Streamlit dashboard and handle interactions."""

    _init_session_state()

    st.title("Groq Agentic Insight Dashboard")
    st.caption("Conversational analysis powered by Groq Llama 3.3, LangChain, and LangGraph.")

    tool_config, memory_config, is_async = _sidebar_controls()
    tools = get_tools(tool_config)
    memory = get_memory(memory_config)

    agent_executor = build_agent(tools=tools, memory=memory, config=AgentConfig())
    thread_id = st.session_state.get("thread_id", "session-001")
    st.session_state.thread_id = thread_id
    agent_config = {"configurable": {"thread_id": thread_id}}

    prompt = st.text_input("Enter your question or request", key="prompt_input")

    submit = st.button("Send", use_container_width=True)

    _display_messages(st.session_state.messages)
    _render_tool_logs()
    _render_analytics_outputs()

    if submit and prompt:
        with st.spinner("Running agent..."):
            if is_async:
                with suppress(RuntimeError):  # avoid nested event loop errors
                    asyncio.run(_run_async(agent_executor, prompt, agent_config))
            else:
                _run_sync(agent_executor, prompt, agent_config)


if __name__ == "__main__":
    main()
