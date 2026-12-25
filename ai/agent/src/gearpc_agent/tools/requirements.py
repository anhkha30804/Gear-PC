"""The one tool the agent runs itself: it changes what is remembered about the customer, not the shop."""

from gearpc_agent.context.requirements import RequirementsPatch
from gearpc_agent.tools.gateway import ToolDefinition

_parameters = RequirementsPatch.model_json_schema()
# Gemini does not know this key and would log a warning on every call; `apply` refuses unknown fields anyway.
del _parameters["additionalProperties"]

UPDATE_REQUIREMENTS = ToolDefinition(
    name="update_requirements",
    description=(
        "Remember what the customer wants for the rest of the conversation. Call it whenever the customer"
        " states, changes or drops a budget, a purpose, a brand or another firm condition, or decides to take"
        " a product. Send only what changed; everything else stays as it is. Record only what the customer"
        " said in words, never your own suggestions or guesses. Searching for or asking about something is"
        " not a requirement by itself. It can run together with a search."
    ),
    parameters=_parameters,
)
