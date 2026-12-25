"""The {data, message, errors} response shape shared with the Java services (common-lib ApiResponse)."""

from pydantic import BaseModel

SUCCESS_MESSAGE = "SUCCESS"


class ErrorDetail(BaseModel):
    field: str | None = None
    message: str


class ApiResponse[T](BaseModel):
    """`message` is always a static key; request-specific text belongs in `errors`."""

    data: T | None = None
    message: str = SUCCESS_MESSAGE
    errors: list[ErrorDetail] = []
