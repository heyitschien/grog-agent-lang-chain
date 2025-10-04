"""Session memory helpers for the Groq Agentic Insight Dashboard."""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "checkpoints.db"


@dataclass
class MemoryConfig:
    """Configuration for selecting agent memory backend."""

    mode: str = os.getenv("GROQ_AGENT_MEMORY_MODE", "memory")
    db_path: Path = Path(os.getenv("GROQ_AGENT_CHECKPOINT_PATH", DEFAULT_DB_PATH))
    reset: bool = False


def get_memory(config: Optional[MemoryConfig] = None):
    """Return the configured memory backend for the agent."""

    config = config or MemoryConfig()
    mode = config.mode.lower()

    if mode == "sqlite":
        return _build_sqlite_memory(config.db_path, reset=config.reset)

    if mode != "memory":
        raise ValueError(f"Unsupported memory mode: {config.mode}")

    return MemorySaver()


def _build_sqlite_memory(db_path: Path, *, reset: bool = False) -> SqliteSaver:
    """Create a SQLite-backed memory checkpoint store."""

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)

    if reset:
        _reset_sqlite_storage(conn)

    return SqliteSaver(conn)


def _reset_sqlite_storage(conn: sqlite3.Connection) -> None:
    """Drop existing checkpoint tables for a clean start."""

    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS checkpoints")
    cursor.execute("DROP TABLE IF EXISTS checkpoint_blobs")
    conn.commit()


__all__ = ["MemoryConfig", "get_memory"]
