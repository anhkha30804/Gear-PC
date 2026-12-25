"""Makes and reads the PC builds of a customer. The backend picks, checks and prices the parts."""

from typing import Any
from uuid import UUID

import httpx2

from gearpc_mcp.backend.catalog import BackendUnavailableError

VERSIONS_PER_PAGE = 50


class SignInRequiredError(Exception):
    """The customer's token is missing, expired or revoked."""


class BuildRefusedError(Exception):
    """The backend understood the request and said no. The text says why, for the customer to hear."""


class Builds:
    """`authorization` is the customer's own header: the backend decides from it whose builds they are."""

    def __init__(self, http: httpx2.AsyncClient) -> None:
        self._http = http

    async def create(self, body: dict[str, Any], authorization: str | None) -> dict[str, Any]:
        return await self._send("POST", "/pc-builds", authorization, body)

    async def suggest_again(
        self, version_id: UUID, body: dict[str, Any], authorization: str | None
    ) -> dict[str, Any]:
        return await self._send("POST", f"/pc-build-versions/{version_id}/suggestions", authorization, body)

    async def edit(self, version_id: UUID, body: dict[str, Any], authorization: str | None) -> dict[str, Any]:
        return await self._send("POST", f"/pc-build-versions/{version_id}/edits", authorization, body)

    async def version(self, version_id: UUID, authorization: str | None) -> dict[str, Any]:
        return await self._send("GET", f"/pc-build-versions/{version_id}", authorization)

    async def versions(self, build_id: UUID, page: int, authorization: str | None) -> dict[str, Any]:
        """Summaries, newest first."""
        query = f"buildId={build_id}&page={page}&size={VERSIONS_PER_PAGE}"
        return await self._send("GET", f"/pc-build-versions?{query}", authorization)

    async def check(self, body: dict[str, Any]) -> dict[str, Any]:
        """Runs the compatibility rules on any parts; belongs to nobody."""
        return await self._send("POST", "/compatibility/check", None, body)

    async def _send(
        self, method: str, path: str, authorization: str | None, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        headers = {"Authorization": authorization} if authorization else {}
        try:
            response = await self._http.request(method, f"/catalog-service{path}", json=body, headers=headers)
            if response.status_code == httpx2.codes.UNAUTHORIZED:
                raise SignInRequiredError
            if response.status_code in (httpx2.codes.NOT_FOUND, httpx2.codes.CONFLICT):
                raise BuildRefusedError(" ".join(error["message"] for error in response.json()["errors"]))
            response.raise_for_status()
            data: dict[str, Any] = response.json()["data"]
            return data
        except (httpx2.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise BackendUnavailableError(f"{path}: {exc!r}") from exc
