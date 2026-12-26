"""Makes and reads the PC builds of a customer. The backend picks, checks and prices the parts."""

from typing import Any
from uuid import UUID

import httpx2

from gearpc_mcp.backend.customer import send

VERSIONS_PER_PAGE = 50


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

    async def saved(self, authorization: str | None) -> dict[str, Any]:
        """The builds the customer keeps, last saved first."""
        return await self._send("GET", f"/pc-builds/saved?size={VERSIONS_PER_PAGE}", authorization)

    async def check(self, body: dict[str, Any]) -> dict[str, Any]:
        """Runs the compatibility rules on any parts; belongs to nobody."""
        return await self._send("POST", "/compatibility/check", None, body)

    async def _send(
        self, method: str, path: str, authorization: str | None, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return await send(self._http, method, f"/catalog-service{path}", authorization, body)
