"""Turns every failure into the shared envelope, with the same keys as common-lib's CommonErrorCode."""

import logging
from enum import Enum
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from gearpc_agent.api.envelope import ApiResponse, ErrorDetail
from gearpc_agent.conversations.errors import (
    ChatUnavailableError,
    ConversationBusyError,
    ConversationNotFoundError,
    RequestConflictError,
    TooManyTurnsError,
)

logger = logging.getLogger(__name__)

# The error detail whose message is the number of seconds to wait.
RETRY_AFTER_FIELD = "retry_after_seconds"


class ErrorCode(Enum):
    VALIDATION_ERROR = (HTTPStatus.BAD_REQUEST, "Validation failed")
    BAD_REQUEST = (HTTPStatus.BAD_REQUEST, "Bad request")
    UNAUTHORIZED = (HTTPStatus.UNAUTHORIZED, "Unauthorized")
    NOT_FOUND = (HTTPStatus.NOT_FOUND, "Resource not found")
    METHOD_NOT_ALLOWED = (HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed")
    CONFLICT = (HTTPStatus.CONFLICT, "Resource conflict")
    AI_CONVERSATION_BUSY = (HTTPStatus.CONFLICT, "The previous message is still being answered")
    AI_RATE_LIMITED = (HTTPStatus.TOO_MANY_REQUESTS, "Too many messages")
    AI_SERVER_BUSY = (HTTPStatus.SERVICE_UNAVAILABLE, "The assistant is busy, try again in a few minutes")
    AI_RUN_FAILED = (HTTPStatus.BAD_GATEWAY, "The assistant could not answer")
    INTERNAL_ERROR = (HTTPStatus.INTERNAL_SERVER_ERROR, "Internal server error")
    SERVICE_UNAVAILABLE = (HTTPStatus.SERVICE_UNAVAILABLE, "Downstream service unavailable")

    @property
    def status(self) -> HTTPStatus:
        return self.value[0]

    @property
    def default_message(self) -> str:
        return self.value[1]


class ApiError(Exception):
    """An expected failure, answered with its code's status and key."""

    def __init__(self, code: ErrorCode) -> None:
        super().__init__(code.name)
        self.code = code


_CODE_BY_REFUSAL: dict[type[Exception], ErrorCode] = {
    ConversationNotFoundError: ErrorCode.NOT_FOUND,
    ConversationBusyError: ErrorCode.AI_CONVERSATION_BUSY,
    RequestConflictError: ErrorCode.CONFLICT,
    ChatUnavailableError: ErrorCode.SERVICE_UNAVAILABLE,
}

_CODE_BY_STATUS = {
    code.status: code for code in (ErrorCode.BAD_REQUEST, ErrorCode.NOT_FOUND, ErrorCode.METHOD_NOT_ALLOWED)
}


def error_response(
    code: ErrorCode, errors: list[ErrorDetail] | None = None, headers: dict[str, str] | None = None
) -> JSONResponse:
    body = ApiResponse[None](message=code.name, errors=errors or [ErrorDetail(message=code.default_message)])
    return JSONResponse(body.model_dump(), status_code=code.status, headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(_: Request, exc: ApiError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.code is ErrorCode.UNAUTHORIZED else None
        return error_response(exc.code, headers=headers)

    async def handle_refusal(_: Request, exc: Exception) -> JSONResponse:
        return error_response(_CODE_BY_REFUSAL[type(exc)])

    for refusal in _CODE_BY_REFUSAL:
        app.add_exception_handler(refusal, handle_refusal)

    @app.exception_handler(TooManyTurnsError)
    async def handle_too_many_turns(_: Request, exc: TooManyTurnsError) -> JSONResponse:
        # Also in the body: the website's own server does not pass headers on.
        return error_response(
            ErrorCode.AI_RATE_LIMITED,
            [ErrorDetail(field=RETRY_AFTER_FIELD, message=str(exc.retry_after))],
            headers={"Retry-After": str(exc.retry_after)},
        )

    @app.exception_handler(HTTPException)
    async def handle_http(_: Request, exc: HTTPException) -> JSONResponse:
        # Framework errors only (unknown path, wrong method, unreadable body).
        code = _CODE_BY_STATUS.get(HTTPStatus(exc.status_code), ErrorCode.INTERNAL_ERROR)
        return error_response(code, headers=dict(exc.headers) if exc.headers else None)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # loc starts with where the value came from ("body", "query"); clients only need the field.
        details = [
            ErrorDetail(field=".".join(str(part) for part in error["loc"][1:]) or None, message=error["msg"])
            for error in exc.errors()
        ]
        return error_response(ErrorCode.VALIDATION_ERROR, details)

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled exception", exc_info=exc)
        return error_response(ErrorCode.INTERNAL_ERROR)
