import asyncio
import json
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from mcp import Client

from gearpc_mcp.backend.builds import Builds
from gearpc_mcp.backend.cart import Cart
from gearpc_mcp.backend.catalog import Catalog
from gearpc_mcp.server import create_server

BUILD, KEY, AMD = str(uuid4()), str(uuid4()), str(uuid4())
VERSIONS = {no: str(uuid4()) for no in (1, 2, 60)}


def product(
    slot: str | None, name: str, *variants: tuple[int, int], capacity: int | None = None
) -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "name": name,
        "hardwareType": slot,
        "specifications": {"capacity_gb": capacity} if capacity else None,
        "variants": [
            {"id": f"{name}-{price}", "status": "ACTIVE", "price": price, "quantity": quantity}
            for price, quantity in variants
        ],
    }


GPU = product("GPU", "RTX 5060", (9_000_000, 0), (10_000_000, 3), (11_000_000, 5))
RAM = product("RAM", "Kit 16GB", (3_000_000, 9), capacity=16)
CPU = product("CPU", "Ryzen", (5_000_000, 2))
SOLD_OUT = product("CASE", "Case X", (1_000_000, 0))
DISK = product("HDD", "Disk 4TB", (2_000_000, 1))
MONITOR = product(None, "Monitor", (4_000_000, 1))
PRODUCTS = {item["id"]: item for item in (CPU, GPU, RAM, SOLD_OUT, DISK, MONITOR)}


def saved(no: int = 1, **changes: Any) -> dict[str, Any]:
    part = {
        "slot": "GPU",
        "variantId": str(uuid4()),
        "productId": GPU["id"],
        "name": "RTX 5060",
        "quantity": 1,
    }
    prices = {"unitPrice": 10_000_000, "currentUnitPrice": 10_000_000, "available": True, "use": "OPTIONAL"}
    results = [
        {"status": "OK", "message": "Vừa case.", "suggestion": None},
        {"status": "WARNING", "message": "Cần cập nhật BIOS.", "suggestion": "Nhờ shop cập nhật."},
    ]
    return {
        "version": {
            "id": VERSIONS[no],
            "buildId": BUILD,
            "versionNo": no,
            "origin": "SUGGESTED",
            "kind": "RECOMMENDED",
            "budget": 9_500_000,
            "mainNeeds": ["GAMING_AAA"],
            "totalPrice": 10_000_000,
            "score": 50.0,
            "verdict": "VERIFIED",
        },
        "totalPrice": 10_000_000,
        "currentTotalPrice": 10_000_000,
        "available": True,
        "parts": [{**part, **prices}],
        "compatibility": {"results": results},
        **changes,
    }


CART = {
    "items": [
        {
            "productId": GPU["id"],
            "productName": "RTX 5060",
            "variantLabel": None,
            "price": 10_000_000,
            "quantity": 2,
            "subtotal": 20_000_000,
            "available": True,
        },
        {
            "productId": None,
            "productName": None,
            "variantLabel": None,
            "price": None,
            "quantity": 1,
            "subtotal": 0,
            "available": False,
        },
    ],
    "subtotalAmount": 20_000_000,
}


class FakeBackend:
    def __init__(self) -> None:
        self.posted: list[tuple[str, dict[str, Any], str | None]] = []
        self.refusal: tuple[int, str] | None = None
        self.suggestions: dict[str, Any] = {
            "versions": [saved()],
            "notes": {"unmetNeeds": [], "belowMinimum": [], "minimumBudget": None},
        }

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path.removeprefix("/catalog-service")
        token = request.headers.get("authorization")
        if path == "/pc-builds/saved":
            kept = {
                "name": "Máy của Minh",
                "savedAt": "2026-12-25T19:02:03.123456Z",
                "version": saved(2)["version"],
            }
            return self._ok({"content": [kept]})
        if path == "/cart":
            return self._ok(CART)
        if path.startswith("/pc-build") and self.refusal:
            status, message = self.refusal
            return httpx2.Response(
                status, json={"data": None, "errors": [{"field": None, "message": message}]}
            )
        if request.method == "POST":
            self.posted.append((path, json.loads(request.content), token))
            if path == "/compatibility/check":
                results = saved()["compatibility"]["results"]
                return self._ok({"verdict": "INCOMPLETE", "missing_parts": ["CPU"], "results": results})
            return self._ok(saved(2) if path.endswith("/edits") else self.suggestions)
        if path == "/pc-build-versions":
            page = int(request.url.params["page"])
            numbers = [[60, 2], [1]][page]
            return self._ok({"content": [saved(no)["version"] for no in numbers], "last": page == 1})
        if path.startswith("/pc-build-versions/"):
            by_id = {id_: no for no, id_ in VERSIONS.items()}
            return self._ok(saved(by_id[path.rpartition("/")[2]]))
        if path.startswith("/products/"):
            return self._ok(PRODUCTS[path.rpartition("/")[2]])
        if path.startswith("/brands"):
            return self._ok([{"id": AMD, "name": "AMD"}])
        return self._ok([])

    @staticmethod
    def _ok(data: Any) -> httpx2.Response:
        return httpx2.Response(200, json={"data": data, "message": "SUCCESS", "errors": []})


@pytest.fixture
def backend() -> FakeBackend:
    return FakeBackend()


def call(backend: FakeBackend, tool: str, **arguments: Any) -> Any:
    async def run() -> Any:
        http = httpx2.AsyncClient(base_url="http://shop", transport=httpx2.MockTransport(backend.handle))
        async with http, Client(create_server(Catalog(http), Builds(http), Cart(http))) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(run())


def build(backend: FakeBackend, **arguments: Any) -> Any:
    wishes = {"idempotency_key": KEY, "budget": 9_500_000, "main_needs": ["gaming_aaa"]}
    return call(backend, "build_pc", **{**wishes, **arguments})


def error_text(result: Any) -> str:
    assert result.is_error
    return str(result.content[0].text)


def test_wishes_are_translated_for_the_backend(backend: FakeBackend) -> None:
    result = build(
        backend,
        secondary_needs=["ai"],
        resolution="1440p",
        heavy_ai=True,
        min_ram_gb=32,
        chosen_product_ids=[GPU["id"], DISK["id"], MONITOR["id"]],
        owned_product_ids=[SOLD_OUT["id"]],
        owned_parts=[{"part_type": "psu", "name": "Old PSU", "wattage": 650}],
    )
    [(path, body, _)] = backend.posted
    assert (path, body["idempotencyKey"]) == ("/pc-builds", KEY)
    assert body["wishes"] == {
        "budget": 9_500_000,
        "mainNeeds": ["GAMING_AAA"],
        "secondaryNeeds": ["AI"],
        "resolution": "QHD",
        "heavyAi": True,
        # The cheapest variant that is in stock.
        "chosenParts": {"GPU": "RTX 5060-10000000"},
        "ownedParts": {
            "CASE": {"variantId": "Case X-1000000"},
            "PSU": {"name": "Old PSU", "specifications": {"wattage": 650}},
        },
        "brands": {},
        "minRamGb": 32,
        "minSsdGb": None,
    }
    assert [text.partition(":")[0] for text in result.structured_content["ignored"]] == [
        "Monitor",
        "Disk 4TB",
    ]


def test_build_is_returned_with_what_the_customer_must_know(backend: FakeBackend) -> None:
    [found] = build(backend).structured_content["builds"]
    assert (found["version"], found["kind"], found["verdict"]) == (1, "recommended", "verified")
    assert (found["total_price"], found["over_budget_by"]) == (10_000_000, 500_000)
    assert found["checks"] == ["WARNING: Cần cập nhật BIOS. Nhờ shop cập nhật."]
    assert found["parts"][0]["product_id"] == GPU["id"]


def test_a_later_build_joins_the_versions_of_the_first(backend: FakeBackend) -> None:
    build(backend, build_id=BUILD, version=1)
    assert backend.posted[0][0] == f"/pc-build-versions/{VERSIONS[1]}/suggestions"


@pytest.mark.parametrize(("minimum", "hint"), [(15_000_000, "minimum_budget"), (None, "at any price")])
def test_no_build_says_why(backend: FakeBackend, minimum: int | None, hint: str) -> None:
    notes: dict[str, Any] = {"unmetNeeds": [], "belowMinimum": [], "minimumBudget": minimum}
    backend.suggestions = {"versions": [], "notes": notes}
    result = build(backend).structured_content
    assert (result["builds"], result["minimum_budget"]) == ([], minimum)
    assert hint in result["hint"]


def test_a_chosen_part_must_be_in_stock_and_the_only_one_of_its_kind(backend: FakeBackend) -> None:
    assert "Case X cannot be bought now" in error_text(build(backend, chosen_product_ids=[SOLD_OUT["id"]]))
    twice = build(
        backend, chosen_product_ids=[GPU["id"]], owned_parts=[{"part_type": "gpu", "name": "GTX 1070"}]
    )
    assert "More than one part for: gpu" in error_text(twice)
    assert backend.posted == []


def test_change_build(backend: FakeBackend) -> None:
    new = {"product_ids": [CPU["id"], RAM["id"]], "ram_gb": 32, "remove": ["hdd"]}
    result = call(backend, "change_build", idempotency_key=KEY, build_id=BUILD, version=1, **new)
    [(path, body, _)] = backend.posted
    # Version 1 is on the second page.
    assert path == f"/pc-build-versions/{VERSIONS[1]}/edits"
    assert body["changes"] == {
        "CPU": {"variantId": "Ryzen-5000000", "quantity": 1},
        "RAM": {"variantId": "Kit 16GB-3000000", "quantity": 2},
    }
    assert body["removedSlots"] == ["HDD"]
    assert result.structured_content["builds"][0]["version"] == 2


def test_parts_the_build_already_has_are_left_alone(backend: FakeBackend) -> None:
    def change(*products: dict[str, Any]) -> Any:
        ids = [item["id"] for item in products]
        return call(backend, "change_build", idempotency_key=KEY, build_id=BUILD, version=1, product_ids=ids)

    change(GPU, CPU)
    assert list(backend.posted[0][1]["changes"]) == ["CPU"]
    assert "already has these parts" in error_text(change(GPU))
    assert "ram_gb" in error_text(change(RAM))


@pytest.mark.parametrize("wanted", [24, 8, 128])
def test_ram_that_cannot_make_the_wanted_total_is_refused(backend: FakeBackend, wanted: int) -> None:
    new = {"product_ids": [RAM["id"]], "ram_gb": wanted}
    result = call(backend, "change_build", idempotency_key=KEY, build_id=BUILD, version=1, **new)
    assert f"16GB per product and cannot make {wanted}GB" in error_text(result)


def test_an_unknown_version_is_refused(backend: FakeBackend) -> None:
    assert "no version 7" in error_text(call(backend, "choose_build", build_id=BUILD, version=7))


def test_versions_are_listed_or_read(backend: FakeBackend) -> None:
    listed = call(backend, "get_builds", build_id=BUILD).structured_content
    assert [item["version"] for item in listed["versions"]] == [60, 2]
    read = call(backend, "get_builds", build_id=BUILD, versions=[2, 1]).structured_content
    assert [item["version"] for item in read["builds"]] == [2, 1]


def test_an_owned_card_of_unknown_power_may_be_the_reason(backend: FakeBackend) -> None:
    backend.suggestions = {
        "versions": [],
        "notes": {"unmetNeeds": [], "belowMinimum": [], "minimumBudget": None},
    }
    card = {"part_type": "gpu", "name": "GTX 1070"}
    assert "rated power" in build(backend, owned_parts=[card]).structured_content["hint"]
    build(backend, owned_parts=[{**card, "power_watts": 150}])
    owned = backend.posted[-1][1]["wishes"]["ownedParts"]["GPU"]
    assert owned["specifications"] == {"tdp_watts": 150}


@pytest.mark.parametrize(
    ("status", "message", "expected"),
    [
        (409, "Case quá ngắn cho card.", "Nothing was changed. Case quá ngắn cho card."),
        (401, "Unauthorized", "sign in again"),
        (500, "secret stack trace", "cannot be reached"),
    ],
)
def test_refusals_are_actionable(backend: FakeBackend, status: int, message: str, expected: str) -> None:
    backend.refusal = (status, message)
    text = error_text(build(backend))
    if status == 500:
        assert "secret" not in text
    else:
        assert expected in text


def test_check_compatibility(backend: FakeBackend) -> None:
    ids = [GPU["id"], RAM["id"]]
    result = call(backend, "check_compatibility", product_ids=ids, ram_kits=2).structured_content
    assert backend.posted[0][1]["quantities"] == {"RAM": 2}
    assert (result["verdict"], result["missing_parts"], len(result["checks"])) == ("incomplete", ["cpu"], 1)
    with_monitor = call(backend, "check_compatibility", product_ids=[GPU["id"], MONITOR["id"]])
    assert "Monitor" in error_text(with_monitor)


def test_saved_builds_are_listed_and_opened(backend: FakeBackend) -> None:
    listed = call(backend, "get_saved_builds").structured_content
    [item] = listed["saved"]
    assert (item["number"], item["name"], item["version"]) == (1, "Máy của Minh", 2)
    assert (item["saved_on"], listed["builds"]) == ("2026-12-26", [])
    opened = call(backend, "get_saved_builds", open_number=1).structured_content
    assert [build["version"] for build in opened["builds"]] == [2]
    assert "has 1 saved" in error_text(call(backend, "get_saved_builds", open_number=2))


def test_the_cart_keeps_lines_that_are_gone(backend: FakeBackend) -> None:
    cart = call(backend, "get_cart").structured_content
    assert (cart["total_price"], [line["available"] for line in cart["lines"]]) == (20_000_000, [True, False])
    assert (cart["lines"][0]["line_total"], cart["lines"][1]["unit_price"]) == (20_000_000, None)
