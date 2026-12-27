"""Sends a message and streams the answer as server-sent events."""

from collections.abc import AsyncIterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, StringConstraints, field_validator

from gearpc_agent.api.auth import AccessToken, CurrentUser
from gearpc_agent.api.conversations import Chat, TurnView
from gearpc_agent.api.envelope import ApiResponse, ErrorDetail
from gearpc_agent.api.errors import ErrorCode
from gearpc_agent.conversations.chat import ChatEvent, Completed, Delta, Failed, Searching, Started

MAX_MESSAGE_CHARS = 4_000

router = APIRouter(prefix="/conversations", tags=["chat"])


class ChatRequest(BaseModel):
    # Chosen by the client. Sending it again never creates a second turn.
    request_id: UUID
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_MESSAGE_CHARS)
    ]

    @field_validator("message")
    @classmethod
    def refuse_nul(cls, message: str) -> str:
        if "\x00" in message:
            raise ValueError("must not contain NUL characters")  # Postgres cannot store them
        return message


class StartedView(BaseModel):
    turn_id: UUID
    turn_no: int


class DeltaView(BaseModel):
    text: str


@router.post("/{conversation_id}/chat", response_class=StreamingResponse)
async def send_message(
    conversation_id: UUID, body: ChatRequest, user_id: CurrentUser, token: AccessToken, chat: Chat
) -> StreamingResponse:
    """Events: `start`, any `searching` and `delta`s, then `completed` or `error`. Each `data` is the usual
    envelope. On `searching`, drop the text shown so far: the answer starts after the last one."""
    events = await chat.start(conversation_id, user_id, body.request_id, body.message, token)
    return StreamingResponse(
        _to_sse(events),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )


async def _to_sse(events: AsyncIterator[ChatEvent]) -> AsyncIterator[str]:
    async for event in events:
        name, body = _describe(event)
        yield f"event: {name}\ndata: {body.model_dump_json()}\n\n"


def _describe(event: ChatEvent) -> tuple[str, BaseModel]:
    match event:
        case Started():
            return "start", ApiResponse(data=StartedView(turn_id=event.turn_id, turn_no=event.turn_no))
        case Searching():
            return "searching", ApiResponse[None]()
        case Delta():
            return "delta", ApiResponse(data=DeltaView(text=event.text))
        case Completed():
            return "completed", ApiResponse(data=TurnView.model_validate(event.turn))
        case Failed():
            code = ErrorCode.AI_SERVER_BUSY if event.busy else ErrorCode.AI_RUN_FAILED
            return "error", ApiResponse[None](
                message=code.name, errors=[ErrorDetail(message=code.default_message)]
            )
