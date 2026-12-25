"""Expected reasons a request on a conversation is refused."""


class ConversationNotFoundError(Exception):
    """It does not exist, or belongs to someone else."""


class ConversationBusyError(Exception):
    """Another turn is still being answered."""


class RequestConflictError(Exception):
    """The request id was already used for something this request cannot continue."""


class ChatUnavailableError(Exception):
    """No LLM is configured."""
