"""Python REPL tool with safe execution context and analytics capture."""

from __future__ import annotations

import base64
import contextlib
import copy
import io
import json
import logging
from typing import Any, Dict, List, Optional

from langchain_experimental.tools.python.tool import PythonREPLTool


logger = logging.getLogger(__name__)


SAFE_GLOBALS = {
    "__builtins__": {
        "print": print,
        "range": range,
        "len": len,
        "sum": sum,
        "min": min,
        "max": max,
        "abs": abs,
        "__import__": __import__,
    },
}


def _snapshot_matplotlib_figures() -> set[int]:
    try:
        import matplotlib.pyplot as plt  # type: ignore
    except Exception:  # pragma: no cover - matplotlib optional
        return set()
    return set(plt.get_fignums())


def _capture_new_figures(previous: set[int]) -> List[Dict[str, Any]]:
    try:
        import matplotlib.pyplot as plt  # type: ignore
    except Exception:  # pragma: no cover - matplotlib optional
        return []

    new_figures: List[Dict[str, Any]] = []
    for fig_id in plt.get_fignums():
        if fig_id in previous:
            continue
        figure = plt.figure(fig_id)
        buffer = io.BytesIO()
        try:
            figure.savefig(buffer, format="png")
            encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
            new_figures.append(
                {
                    "figure_id": fig_id,
                    "format": "png",
                    "base64": encoded,
                }
            )
        except Exception:  # pragma: no cover - serialization failure
            logger.exception("Failed to serialize matplotlib figure %s", fig_id)
        finally:
            buffer.close()
            plt.close(figure)
    return new_figures


def _maybe_serialize_dataframe(obj: Any) -> Optional[Dict[str, Any]]:
    try:
        import pandas as pd  # type: ignore
    except Exception:  # pragma: no cover - pandas optional
        return None

    if isinstance(obj, pd.DataFrame):
        return {
            "type": "pandas.DataFrame",
            "orient": "split",
            "data": obj.to_json(orient="split"),
        }
    if isinstance(obj, pd.Series):
        return {
            "type": "pandas.Series",
            "orient": "split",
            "data": obj.to_json(orient="split"),
        }
    return None


def _maybe_serialize_array(obj: Any) -> Optional[Dict[str, Any]]:
    try:
        import numpy as np  # type: ignore
    except Exception:  # pragma: no cover - numpy optional
        return None

    if isinstance(obj, np.ndarray):
        return {
            "type": "numpy.ndarray",
            "shape": obj.shape,
            "data": obj.tolist(),
        }
    return None


def _build_payload(
    *,
    stdout: str,
    result: Any,
    figures: List[Dict[str, Any]],
    error: Optional[str] = None,
) -> Dict[str, Any]:
    dataframe_artifacts: List[Dict[str, Any]] = []
    array_artifacts: List[Dict[str, Any]] = []

    result_type = type(result).__name__ if result is not None else None
    result_text: Optional[str] = None

    dataframe_payload = _maybe_serialize_dataframe(result)
    if dataframe_payload:
        dataframe_artifacts.append(dataframe_payload)

    array_payload = _maybe_serialize_array(result)
    if array_payload:
        array_artifacts.append(array_payload)

    if isinstance(result, str):
        result_text = result
    elif result is not None:
        try:
            result_text = str(result)
        except Exception:  # pragma: no cover - repr fallback
            result_text = repr(result)

    payload: Dict[str, Any] = {
        "tool": "python_repl",
        "stdout": stdout,
        "result_text": result_text,
        "result_type": result_type,
        "artifacts": {
            "dataframes": dataframe_artifacts,
            "arrays": array_artifacts,
            "figures": figures,
        },
        "error": error,
    }

    return payload


class CapturingPythonREPLTool(PythonREPLTool):
    """Python REPL tool that captures stdout and analytics artifacts."""

    def run(self, command: str) -> str:  # type: ignore[override]
        buffer = io.StringIO()
        figure_snapshot = _snapshot_matplotlib_figures()

        error: Optional[str] = None
        try:
            with contextlib.redirect_stdout(buffer):
                result = super().run(command)
        except Exception as exc:  # pragma: no cover - rely on payload handling
            result = None
            error = f"{type(exc).__name__}: {exc}"
            logger.exception("Python REPL execution failed")

        stdout = buffer.getvalue().strip()
        figures = _capture_new_figures(figure_snapshot)

        payload = _build_payload(
            stdout=stdout,
            result=result,
            error=error,
            figures=figures,
        )

        try:
            return json.dumps(payload, ensure_ascii=False)
        except TypeError:
            payload["result_text"] = payload.get("result_text") or repr(result)
            return json.dumps(payload, ensure_ascii=False)


def load_python_repl_tool() -> Optional[PythonREPLTool]:
    """Instantiate the Python REPL tool with a restricted environment."""

    try:
        tool = CapturingPythonREPLTool()
        safe_globals = copy.deepcopy(SAFE_GLOBALS)
        tool.python_repl.globals = safe_globals
        tool.python_repl.locals = {}
        return tool
    except Exception:  # pragma: no cover - safety fallback
        logger.exception("Failed to initialize Python REPL tool")
        return None
