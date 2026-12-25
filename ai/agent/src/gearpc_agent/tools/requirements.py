"""The one tool the agent runs itself: it changes what is remembered about the customer, not the shop."""

from typing import Any

from gearpc_agent.context.requirements import RequirementsPatch
from gearpc_agent.tools.gateway import ToolDefinition


def _plain(schema: Any, definitions: dict[str, Any]) -> Any:
    """Without what Gemini does not know: references, which it does not follow, and additionalProperties,
    which logs a warning on every call. `apply` refuses unknown fields anyway."""
    if isinstance(schema, dict):
        if "$ref" in schema:
            return _plain(definitions[schema["$ref"].rpartition("/")[2]], definitions)
        hidden = ("$defs", "additionalProperties")
        return {key: _plain(value, definitions) for key, value in schema.items() if key not in hidden}
    if isinstance(schema, list):
        return [_plain(item, definitions) for item in schema]
    return schema


_schema = RequirementsPatch.model_json_schema()

UPDATE_REQUIREMENTS = ToolDefinition(
    name="update_requirements",
    description=(
        "Remember what the customer wants for the rest of the conversation. Call it whenever the customer"
        " states, changes or drops a budget, a use, a brand, a part they own or another firm condition, or"
        " decides to take a product. Send only what changed; everything else stays as it is. Record only what"
        " the customer said in words, never your own suggestions or guesses. Searching for or asking about"
        " something is not a requirement by itself. It can run together with a search or build_pc,"
        " and is done first."
    ),
    parameters=_plain(_schema, _schema.get("$defs", {})),
)
