"""Tavily search tool integration."""

from __future__ import annotations

import os
from typing import Optional, Type

from langchain_tavily import TavilySearch
from langchain_tavily.tavily_search import TavilySearchInput
from pydantic import model_validator


class _SanitizedTavilyInput(TavilySearchInput):
    """Relaxed schema that normalizes stringified parameter values."""

    @model_validator(mode="before")
    @classmethod
    def _coerce_values(cls, values):
        if not isinstance(values, dict):
            return values

        def _coerce_bool(key: str) -> None:
            value = values.get(key)
            if isinstance(value, str):
                lowered = value.strip().lower()
                if lowered in {"", "null", "none"}:
                    values[key] = None
                elif lowered in {"true", "false"}:
                    values[key] = lowered == "true"

        def _coerce_list(key: str) -> None:
            value = values.get(key)
            if isinstance(value, str):
                lowered = value.strip().lower()
                if lowered in {"", "null", "none"}:
                    values[key] = None
                else:
                    values[key] = [item.strip() for item in value.split(",") if item.strip()]
            elif value in ({}, [], ""):  # treat empty containers as None
                values[key] = None

        def _coerce_str(key: str) -> None:
            value = values.get(key)
            if isinstance(value, str) and value.strip().lower() in {"null", "none", ""}:
                values[key] = None

        for field in ("include_images", "include_favicon"):
            _coerce_bool(field)

        for field in ("include_domains", "exclude_domains"):
            _coerce_list(field)

        for field in ("time_range", "search_depth", "topic"):
            _coerce_str(field)

        for field in ("start_date", "end_date"):
            _coerce_str(field)

        return values


class SanitizedTavilySearch(TavilySearch):
    args_schema: Type[TavilySearchInput] = _SanitizedTavilyInput


def load_tavily_search_tool(max_results: int = 3) -> Optional[TavilySearch]:
    """Create the Tavily search tool if API key is available."""

    if not os.getenv("TAVILY_API_KEY"):
        return None

    return SanitizedTavilySearch(max_results=max_results)
