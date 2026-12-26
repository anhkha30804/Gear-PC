"""Expected reasons a request on a conversation is refused."""


class ConversationNotFoundError(Exception):
    """It does not exist, or belongs to someone else."""


class ConversationBusyError(Exception):
    """Another turn is still being answered."""


class RequestConflictError(Exception):
    """The request id was already used for something this request cannot continue."""


class ChatUnavailableError(Exception):
    """No LLM is configured, or messages cannot be counted."""


class TooManyTurnsError(Exception):
    """The customer sent as many messages as they may for now."""

    def __init__(self, retry_after: int) -> None:
        super().__init__(f"retry after {retry_after} s")
        # In seconds.
        self.retry_after = retry_after
