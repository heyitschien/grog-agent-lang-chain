# Building an Agentic LangChain Application

## Overview
Develop agent-driven applications that let large language models (LLMs) select tools, retrieve data, and deliver grounded answers. This guide synthesizes the official LangChain agent tutorial, a Streamlit deployment walkthrough, and an IBM Granite-based enterprise example to help you build, launch, and operate a production-ready agentic experience.

- **[Primary tutorial]** [Build an Agent – LangChain](https://python.langchain.com/docs/tutorials/agents/)
- **[UI & deployment]** [Building Agentic Application Using Streamlit and LangChain – KDnuggets](https://www.kdnuggets.com/building-agentic-application-using-streamlit-and-langchain)
- **[Enterprise tooling]** [Using LangChain Tools to Build an AI Agent – IBM](https://www.ibm.com/think/tutorials/using-langchain-tools-to-build-an-ai-agent)

## Prerequisites
- **Python environment**: Python 3.10+ (aligns with LangChain/Streamlit tutorials) or managed runtime such as IBM watsonx notebook.
- **Accounts & API keys**
  - **LLM provider** (OpenAI, Anthropic, Groq, IBM watsonx, etc.).
  - **Search/Retrieval** (Tavily, Ionic Commerce, weather APIs) when tools require external lookups.
  - **Observability** (LangSmith workspace) for tracing.
- **Packages**
  - `langchain`, `langchain-community`, `langgraph`, `langchain-tavily`, `python-dotenv`, plus provider SDKs.
  - Optional: `streamlit`, `groq`, `watsonx` SDKs.
- **Vector or knowledge base** (optional) if combining agentic planning with retrieval-augmented generation (RAG).

## Project Setup
1. **Install dependencies** (`pip install` or poetry). Example minimal setup:
   ```bash
   pip install "langchain[openai]" langchain-community langgraph langchain-tavily python-dotenv
   ```
2. **Configure environment variables** in `.env`:
   ```ini
   OPENAI_API_KEY="sk-..."
   TAVILY_API_KEY="tvly-..."
   LANGCHAIN_TRACING_V2="true"
   LANGCHAIN_API_KEY="ls-..."  # optional LangSmith
   ```
3. **Load variables** at runtime:
   ```python
   from dotenv import load_dotenv
   load_dotenv()
   ```
4. **(Optional) Create LangSmith project** to inspect agent traces ([LangChain tutorial](https://python.langchain.com/docs/tutorials/agents/)).

## Step 1 – Define Tools
Adapt tool selection to your use case. LangChain’s Tavily search tool is featured in the official tutorial.
```python
from langchain_tavily import TavilySearch

search_tool = TavilySearch(max_results=2)
```
Add domain tools such as calculator, weather, or internal APIs by wrapping Python callables with `langchain_core.tools.Tool` or LangChain tool decorators.

## Step 2 – Initialize the Model
Use any chat model supporting tool calling. Example with OpenAI’s responses client:
```python
from langchain.chat_models import init_chat_model

model = init_chat_model(
    "gpt-4o-mini",  # choose model available to you
    temperature=0,
)
```
For Groq’s Llama 3.3 (KDnuggets article) or IBM Granite (IBM tutorial), initialize the respective SDK (`ChatGroq`, `ChatWatsonx`) and ensure credentials are loaded.

## Step 3 – Build the Agent Graph
LangChain’s quick-start uses LangGraph’s `create_react_agent` to wire the model and tool set ([LangChain tutorial](https://python.langchain.com/docs/tutorials/agents/); [LangGraph agents guide](https://langchain-ai.github.io/langgraph/agents/agents/)).
```python
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver  # a.k.a. InMemorySaver in newer releases

memory = MemorySaver()
agent_executor = create_react_agent(
    model,
    tools=[search_tool],
    checkpointer=memory,
)
```
Configure a `thread_id` per conversation to leverage memory checkpoints. When upgrading to the newest LangGraph builds, import `InMemorySaver` from the same module; it is API-compatible with `MemorySaver`.

## Step 4 – Execute the Agent
```python
config = {"configurable": {"thread_id": "session-001"}}

user_message = {
    "role": "user",
    "content": "Find today’s weather in San Francisco and summarize it",
}

for step in agent_executor.stream({"messages": [user_message]}, config):
    # Each step contains updated messages or tool calls
    latest = step["messages"][-1]
    latest.pretty_print()
```
- **Streaming messages**: Use `stream_mode="values"` to emit intermediate tool calls and final answers.
- **Token streaming**: Switch to `stream_mode="messages"` and call `step.text()` for realtime token output (LangChain tutorial).
- **Async streaming**: Prefer `agent_executor.astream()` when you need non-blocking UI updates or server push ([LangGraph streaming how-to](https://langchain-ai.github.io/langgraph/how-tos/streaming/)).
  ```python
  async for token, metadata in agent_executor.astream(
      {"messages": [user_message]},
      config,
      stream_mode="messages",
  ):
      print("Token:", token.text())
      print("Lane:", metadata.get("langgraph_node"))
  ```

## Step 5 – Add Memory & Conversation Management
- **MemorySaver** persists state keyed by `thread_id` so the agent remembers prior turns.
- **Resetting**: Create new `thread_id` values when you need a stateless conversation.
- **Session storage**: Streamlit demo stores chat history and generated figures inside `st.session_state` (KDnuggets).
- **Persistent checkpoints**: Swap in `SqliteSaver` or another LangGraph checkpoint backend when you need long-lived memory across restarts.

## Advanced Memory Patterns
- **SQLite-backed memory** ([focused.io guide](https://dev.to/focused_dot_io/customizing-memory-in-langgraph-agents-for-better-conversations-3l10)) keeps dialogue history durable across deployments:
  ```python
  import sqlite3
  from langchain_openai import ChatOpenAI
  from langgraph.checkpoint.sqlite import SqliteSaver
  from langgraph.prebuilt import create_react_agent

  conn = sqlite3.connect("checkpoints.db", check_same_thread=False)
  memory = SqliteSaver(conn)
  agent_executor = create_react_agent(model, tools, checkpointer=memory)
  ```
- **Security-sensitive workloads**: Combine persistent memory with encryption/anonymization if storing personal data (see [SecureMemorySystem example](https://medium.com/@nomannayeem/building-ai-agents-that-actually-remember-a-developers-guide-to-memory-management-in-2025-062fd0be80a1)).

## Optional – Build a Streamlit Frontend
Follow the KDnuggets workflow to deliver a responsive UI:
- **Layout**: Sidebar for tool toggles, main column for chat messages, Matplotlib figures, and status banners.
- **Tool orchestration**: Combine Tavily search, Python REPL (`langchain_experimental.tools.PythonREPLTool`), and Groq’s `ChatGroq` model for multimodal reasoning.
- **State management**: Cache `MemorySaver`, conversation history, and generated artifacts (charts) in session state, resetting with a “Clear history” button.
- **Deployment**: Click *Create Streamlit App* in Deepnote or deploy via `streamlit run app.py`; share the generated link (KDnuggets article).

## Enterprise Example – IBM Granite Agent
The IBM tutorial demonstrates a multi-tool ReAct agent running on watsonx.ai:
- **Runtime setup**: Provision watsonx project, runtime service, and API key, then connect notebook credentials.
- **Dependencies**: Install `langchain-ibm`, `langgraph`, `youtube_search`, `pyowm`, `ionic-langchain`, and `python-dotenv` inside the notebook.
- **Tool catalog**: Register `YouTubeSearchTool`, `OpenWeatherMapAPIWrapper`, and `IonicTool` from LangChain Community integrations.
- **Agent execution**: Invoke `create_react_agent(ChatWatsonx(...), tools)`; inspect `response.additional_kwargs["tool_calls"]` to confirm tool selection before executing them.
- **Commerce workflow**: Use the Ionic Commerce tool to fetch product catalogs (e.g., suitcases under $100) and return structured shopping results.

## Testing & Observability
- **LangSmith traces**: Capture reasoning steps, tool calls, and latencies for every run ([LangChain tutorial](https://python.langchain.com/docs/tutorials/agents/)).
- **Replay sessions**: Export transcripts from Streamlit or notebook runs to verify accuracy.
- **Regression tests**: Record representative prompts and expected tool calls; combine with contract tests for external APIs.

## Hardening & Best Practices
- **Rate limiting**: Implement exponential backoff or request queues when tools have quota limits (KDnuggets app includes retry logic).
- **Guardrails**: Validate tool arguments (e.g., schema checks, price limits) before execution; sanitize Python REPL outputs.
- **Cost controls**: Monitor token usage, especially when streaming tokens or calling expansive search tools.
- **Fallbacks**: Provide default responses when external APIs fail; log errors for replay.

## Troubleshooting Checklist
- **Tool not found**: Ensure the tool list passed to `create_react_agent` includes all registered tools.
- **Missing memory**: Verify `checkpointer=MemorySaver()` and consistent `thread_id` keys.
- **Streamlit freezes**: Clear session state objects holding large payloads (e.g., Matplotlib figures) or throttle tool retries.
- **IBM runtime auth errors**: Reconfirm watsonx project association and API key scope (IBM tutorial Step 2).

## Next Steps
- **Extend with RAG**: Pair the agent with a retriever tool (LangGraph Agentic RAG tutorial) for knowledge-grounded answers.
- **Add evaluation**: Use LangSmith or custom scripts to grade outputs and iterate prompt/tool design.
- **Automate deployment**: Containerize Streamlit or notebook-based agents and schedule uptime checks.

## Reference Links
- LangChain agent tutorial: <https://python.langchain.com/docs/tutorials/agents/>
- LangGraph agents guide: <https://langchain-ai.github.io/langgraph/agents/agents/>
- LangGraph streaming how-to: <https://langchain-ai.github.io/langgraph/how-tos/streaming/>
- KDnuggets Streamlit walkthrough: <https://www.kdnuggets.com/building-agentic-application-using-streamlit-and-langchain>
- IBM Granite toolkit guide: <https://www.ibm.com/think/tutorials/using-langchain-tools-to-build-an-ai-agent>
- LangGraph persistent memory guide: <https://dev.to/focused_dot_io/customizing-memory-in-langgraph-agents-for-better-conversations-3l10>
- Secure agent memory practices: <https://medium.com/@nomannayeem/building-ai-agents-that-actually-remember-a-developers-guide-to-memory-management-in-2025-062fd0be80a1>
