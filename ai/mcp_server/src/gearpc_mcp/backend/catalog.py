"""Reads the shop's public catalog and search APIs through the gateway."""

import time
from typing import Any
from uuid import UUID

import httpx2

CATEGORY_CACHE_SECONDS = 600


class BackendUnavailableError(Exception):
    """The shop did not answer, or answered something unusable."""


class Catalog:
    def __init__(
        self, http: httpx2.AsyncClient, category_cache_seconds: int = CATEGORY_CACHE_SECONDS
    ) -> None:
        self._http = http
        self._category_cache_seconds = category_cache_seconds
        self._categories: list[dict[str, Any]] = []
        self._categories_expire_at = 0.0

    async def search(self, params: dict[str, Any]) -> dict[str, Any]:
        """By relevance."""
        data: dict[str, Any] = await self._get("/search-service/products/search", params)
        return data

    async def browse(self, params: dict[str, Any]) -> dict[str, Any]:
        """Sorted by price, which the search service cannot do."""
        data: dict[str, Any] = await self._get("/catalog-service/products", params)
        return data

    async def product(self, product_id: UUID) -> dict[str, Any] | None:
        data: dict[str, Any] | None = await self._get(
            f"/catalog-service/products/{product_id}", missing_ok=True
        )
        return data

    async def brands(self, category_id: str | None) -> list[dict[str, Any]]:
        data: list[dict[str, Any]] = await self._get(
            "/catalog-service/brands", {"categoryId": category_id} if category_id else None
        )
        return data

    async def category_id(self, hardware_type: str) -> str | None:
        """The top category of a hardware type; its sub-categories are included by every filter."""
        if time.monotonic() >= self._categories_expire_at:
            self._categories = await self._get("/catalog-service/categories")
            self._categories_expire_at = time.monotonic() + self._category_cache_seconds
        same_type = {
            category["id"]: category
            for category in self._categories
            if category["hardwareType"] == hardware_type
        }
        return next(
            (id_ for id_, category in same_type.items() if category["parentId"] not in same_type), None
        )

    async def _get(self, path: str, params: dict[str, Any] | None = None, *, missing_ok: bool = False) -> Any:
        try:
            response = await self._http.get(path, params=params)
            if missing_ok and response.status_code == httpx2.codes.NOT_FOUND:
                return None
            response.raise_for_status()
            return response.json()["data"]
        except (httpx2.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise BackendUnavailableError(f"{path}: {exc!r}") from exc
