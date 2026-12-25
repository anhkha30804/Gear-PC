"""Estimates prompt size without calling the provider."""

import math

# English averages about 4 bytes per token. Accented Vietnamese letters take 2-3 bytes each, so counting
# bytes rather than characters keeps the estimate from running low on Vietnamese text.
# Measured with gemini-3.5-flash-lite on Vietnamese chats: 16-64% above the real count, so on the safe side.
BYTES_PER_TOKEN = 3
# Role and separators that the provider adds around each message.
MESSAGE_OVERHEAD_TOKENS = 4


def estimate_tokens(text: str) -> int:
    """Approximate, not a count from the model's tokenizer."""
    return math.ceil(len(text.encode()) / BYTES_PER_TOKEN) + MESSAGE_OVERHEAD_TOKENS
