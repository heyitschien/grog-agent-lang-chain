# Repository Guidelines

## Project Structure & Module Organization
`groq-agent-dashboard/` contains the production code. `app.py` is the Streamlit entry point, coordinating sidebar controls, session state, and async/sync agent execution. `agent.py` builds the Groq-powered LangGraph executor, while `memory.py` manages in-memory vs SQLite checkpoints (`checkpoints.db`). Tool adapters live under `tools/` and follow the `load_*` naming pattern so optional integrations degrade gracefully. Planning notes and product briefs are kept in `docs/` for quick context. Place any new datasets or fixtures next to the module that owns them, and prefer package-level `__init__.py` files to expose intentional APIs.

## Build, Test, and Development Commands
Install dependencies once with `python -m pip install -r groq-agent-dashboard/requirements.txt`. Launch the dashboard locally using `streamlit run groq-agent-dashboard/app.py`. A fast connectivity smoke check is available via `python -m groq-agent-dashboard.agent`, which exercises the default Groq LLM and LangSmith tracing. When iterating on stateful features, start Streamlit with `streamlit run` in a fresh shell to avoid stale session state.

## Coding Style & Naming Conventions
Target Python 3.10+ with 4-space indentation and type hints (mirroring existing modules). Use descriptive docstrings and `dataclass` configs for option bundles. Keep classes in `CamelCase`, functions and module-level variables in `snake_case`, and constants/environment keys in `UPPER_SNAKE_CASE`. New tools should expose a `load_*` helper that returns an optional `BaseTool` and log failures via the shared logger.

## Testing Guidelines
The repository does not yet ship automated tests; add a `tests/` package mirroring the module hierarchy (e.g., `tests/test_agent.py`). Prefer `pytest` fixtures to exercise tool fallbacks and memory reset logic. Run tests with `pytest` from the repo root, and include at least one async scenario covering the streaming path plus a regression for the SQLite reset flow. Document manual Streamlit verification steps alongside the test results.

## Commit & Pull Request Guidelines
No Git history ships with this snapshot; default to Conventional Commits (`feat:`, `fix:`, `chore:`) with subjects ≤72 characters and body explaining motivation and follow-up. Reference issue IDs in the body where applicable. Pull requests should describe the user impact, outline testing performed, and include screenshots or terminal captures for UI or CLI updates. Request review from an agent owner before merge when touching `app.py` or `agent.py`.

## Configuration & Secrets
Create a `.env` file exporting `GROQ_API_KEY`, `TAVILY_API_KEY`, `GITHUB_TOKEN`, and optional `LANGCHAIN_TRACING_V2=true` plus `LANGCHAIN_API_KEY`/`LANGCHAIN_PROJECT` when tracing. The dashboard stores SQLite checkpoints beside the code; set `GROQ_AGENT_CHECKPOINT_PATH` to override location, and toggle memory modes via `GROQ_AGENT_MEMORY_MODE=sqlite`. Never commit real credentials; share mock values in `.env.example` updates instead.
