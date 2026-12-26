"""Turns a tool result into the short text the LLM reads. The code keeps the full result."""

import json
from typing import Any

from gearpc_agent.context.tokens import estimate_tokens
from gearpc_agent.limits import DEFAULT_LIMITS


def compact(result: dict[str, Any], max_tokens: int = DEFAULT_LIMITS.max_tool_result_tokens) -> str:
    """Drops empty fields; if still too long, whole products from the end, never part of the JSON text."""
    slim = _without_empty(result)
    text = _dump(slim)
    products = slim.get("products", [])
    omitted = 0
    while estimate_tokens(text) > max_tokens and len(products) > 1:
        products = products[:-1]
        omitted += 1
        # Told to the model, so that it does not take the list for complete.
        text = _dump({**slim, "products": products, "omitted_products": omitted})
    return text


def _without_empty(value: Any) -> Any:
    """Removes null, empty text and empty lists. Zero and false stay: "0 in stock" is information."""
    if isinstance(value, dict):
        slim = {key: _without_empty(item) for key, item in value.items()}
        return {key: item for key, item in slim.items() if item not in (None, "", [], {})}
    if isinstance(value, list):
        return [_without_empty(item) for item in value]
    return value


def _dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
