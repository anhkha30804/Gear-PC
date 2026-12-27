"""How much a customer, a turn and a call may use. `config.Settings` reads each from the environment."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Limits(BaseModel):
    """The defaults come from the design document and from measured conversations. The bounds keep out values
    that would break the assistant rather than tune it."""

    model_config = ConfigDict(frozen=True)

    # New messages one customer may send, over all their conversations. 0 means no limit.
    chat_turns_per_minute: int = Field(default=6, ge=0)
    chat_turns_per_day: int = Field(default=100, ge=0)

    # The whole answer. The website stops waiting for it after 60 seconds.
    turn_timeout_seconds: int = Field(default=45, ge=10, le=55)
    # One request of the correction, so that the whole turn stays within its own limit.
    correction_timeout_seconds: int = Field(default=15, ge=1)

    # What the LLM sees of the conversation. The turns include the one being answered.
    context_turns: int = Field(default=10, ge=1, le=50)
    max_input_tokens: int = Field(default=16_000, ge=8_000)
    max_history_tokens: int = Field(default=5_000, ge=0)

    # More rounds than this would reach LangGraph's own limit of steps.
    max_tool_rounds: int = Field(default=6, ge=1, le=8)
    max_tool_calls_per_round: int = Field(default=4, ge=1, le=10)
    # Rounds in which every call failed: one is a chance to correct the arguments, two is a dead end.
    max_failed_tool_rounds: int = Field(default=2, ge=1)
    # Checked between rounds, so the last one may exceed it.
    max_tool_tokens: int = Field(default=6_000, ge=500)
    max_tool_result_tokens: int = Field(default=2_500, ge=500)

    tool_timeout_seconds: int = Field(default=5, ge=1, le=30)
    # Counts the first call. Safe also for the tools that write: they carry an idempotency key.
    tool_attempts: int = Field(default=2, ge=1, le=5)
    # After a failure, further calls fail at once for this long, so one turn does not wait for every call.
    tool_pause_seconds: int = Field(default=15, ge=0)

    # Gemini counts its hidden thinking here too, so this is more than the visible answer needs.
    llm_max_output_tokens: int = Field(default=4_000, ge=500)
    llm_timeout_seconds: int = Field(default=30, ge=5)
    # Counts the first request. Being refused for a key is not an attempt: the next key is tried.
    llm_attempts: int = Field(default=2, ge=1, le=5)
    # All customers together. One answer takes several requests.
    llm_requests_per_minute: int = Field(default=20, ge=1)

    @model_validator(mode="after")
    def fit_together(self) -> Self:
        for smaller, larger in (
            ("correction_timeout_seconds", "turn_timeout_seconds"),
            ("max_history_tokens", "max_input_tokens"),
            ("max_tool_result_tokens", "max_tool_tokens"),
        ):
            if getattr(self, smaller) > getattr(self, larger):
                raise ValueError(f"{smaller} must not be above {larger}")
        return self

    @property
    def history_turns(self) -> int:
        return self.context_turns - 1

    @property
    def lease_seconds(self) -> int:
        """Longer than a turn may take, with room to save it: an expired lease means its process is gone."""
        return self.turn_timeout_seconds + 15


DEFAULT_LIMITS = Limits()
