"""Requests made as the customer: the backend decides from their own header what is theirs."""

from typing import Any

import httpx2

from gearpc_mcp.backend.catalog import BackendUnavailableError


class SignInRequiredError(Exception):
    """The customer's token is missing, expired or revoked."""


class RefusedError(Exception):
    """The backend understood the request and said no. The text says why, for the customer to hear."""


async def send(
    http: httpx2.AsyncClient,
    method: str,
    path: str,
    authorization: str | None,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    headers = {"Authorization": authorization} if authorization else {}
    try:
        response = await http.request(method, path, json=body, headers=headers)
        if response.status_code == httpx2.codes.UNAUTHORIZED:
            raise SignInRequiredError
        if response.status_code in (httpx2.codes.NOT_FOUND, httpx2.codes.CONFLICT):
            raise RefusedError(" ".join(error["message"] for error in response.json()["errors"]))
        response.raise_for_status()
        data: dict[str, Any] = response.json()["data"]
        return data
    except (httpx2.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise BackendUnavailableError(f"{path}: {exc!r}") from exc
