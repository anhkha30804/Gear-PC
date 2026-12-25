"""Deletes everything kept about a conversation, not only the rows the user sees."""

from uuid import UUID

from langgraph.checkpoint.base import BaseCheckpointSaver

from gearpc_agent.conversations.errors import ConversationBusyError, ConversationNotFoundError
from gearpc_agent.conversations.repository import ConversationRepository


async def delete_conversation(
    repository: ConversationRepository,
    checkpointer: BaseCheckpointSaver[str],
    conversation_id: UUID,
    user_id: UUID,
) -> None:
    if not await repository.exists(conversation_id, user_id):
        raise ConversationNotFoundError
    # A turn being answered would write its checkpoint again after the delete.
    if await repository.is_answering(conversation_id):
        raise ConversationBusyError
    # The checkpoints go first: if this fails, the conversation is still listed and can be deleted again.
    await checkpointer.adelete_thread(str(conversation_id))
    if not await repository.delete(conversation_id, user_id):
        raise ConversationBusyError
