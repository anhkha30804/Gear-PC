"""Create, list, read and delete the caller's own conversations."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from langgraph.checkpoint.base import BaseCheckpointSaver
from pydantic import BaseModel, ConfigDict

from gearpc_agent.api.auth import CurrentUser
from gearpc_agent.api.envelope import ApiResponse
from gearpc_agent.api.errors import ApiError, ErrorCode
from gearpc_agent.context.builds import BuildCard
from gearpc_agent.context.offers import Offer
from gearpc_agent.context.products import ProductCard
from gearpc_agent.conversations.chat import ChatService
from gearpc_agent.conversations.deletion import delete_conversation
from gearpc_agent.conversations.repository import ConversationRepository, TurnStatus

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 50
MAX_PAGE = 10_000
MAX_BIGINT = 2**63 - 1

router = APIRouter(prefix="/conversations", tags=["conversations"])


class ConversationView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime


class TurnView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    turn_no: int
    status: TurnStatus
    user_text: str
    assistant_text: str | None
    # To show as cards. Prices are from the shop at the time of the answer.
    products: list[ProductCard]
    # The PC builds the answer is about, the main one first.
    builds: list[BuildCard]
    # Cards with a button: saving a build or filling the cart happens only when the customer clicks.
    offers: list[Offer]
    created_at: datetime
    completed_at: datetime | None


class Page[T](BaseModel):
    items: list[T]
    has_more: bool


def get_repository(request: Request) -> ConversationRepository:
    repository: ConversationRepository = request.app.state.conversations
    return repository


def get_chat(request: Request) -> ChatService:
    chat: ChatService = request.app.state.chat
    return chat


def get_checkpointer(request: Request) -> BaseCheckpointSaver[str]:
    checkpointer: BaseCheckpointSaver[str] = request.app.state.checkpointer
    return checkpointer


Repository = Annotated[ConversationRepository, Depends(get_repository)]
Chat = Annotated[ChatService, Depends(get_chat)]
Checkpointer = Annotated[BaseCheckpointSaver[str], Depends(get_checkpointer)]
PageSize = Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_conversation(user_id: CurrentUser, repository: Repository) -> ApiResponse[ConversationView]:
    return ApiResponse(data=ConversationView.model_validate(await repository.create(user_id)))


@router.get("")
async def list_conversations(
    user_id: CurrentUser,
    repository: Repository,
    page: Annotated[int, Query(ge=0, le=MAX_PAGE)] = 0,
    size: PageSize = DEFAULT_PAGE_SIZE,
) -> ApiResponse[Page[ConversationView]]:
    """Most recently used first."""
    found = await repository.list_for_user(user_id, offset=page * size, limit=size + 1)
    items = [ConversationView.model_validate(conversation) for conversation in found[:size]]
    return ApiResponse(data=Page(items=items, has_more=len(found) > size))


@router.get("/{conversation_id}/turns")
async def list_turns(
    conversation_id: UUID,
    user_id: CurrentUser,
    repository: Repository,
    chat: Chat,
    before_turn_no: Annotated[int | None, Query(ge=1, le=MAX_BIGINT)] = None,
    size: PageSize = DEFAULT_PAGE_SIZE,
) -> ApiResponse[Page[TurnView]]:
    """The latest turns, oldest first. For older ones, send the first `turn_no` as `before_turn_no`."""
    # So that a turn cut off by a crash does not look like it is still being answered.
    await chat.recover(conversation_id, user_id)
    found = await repository.latest_turns(
        conversation_id, user_id, before_turn_no=before_turn_no, limit=size + 1
    )
    if found is None:
        raise ApiError(ErrorCode.NOT_FOUND)
    items = [TurnView.model_validate(turn) for turn in reversed(found[:size])]
    return ApiResponse(data=Page(items=items, has_more=len(found) > size))


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete(
    conversation_id: UUID, user_id: CurrentUser, repository: Repository, checkpointer: Checkpointer
) -> None:
    await delete_conversation(repository, checkpointer, conversation_id, user_id)
