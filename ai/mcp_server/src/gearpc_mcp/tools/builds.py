"""Building a whole PC. The LLM reads these descriptions but does not see every argument: the agent fills in
what it recorded about the customer (its own tools/builds.py), so nothing is forgotten or miscopied."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, Literal, get_args
from uuid import UUID, uuid5

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from gearpc_mcp.backend.builds import Builds
from gearpc_mcp.backend.catalog import Catalog
from gearpc_mcp.tools.accessories import Accessory, AccessoryPick, Plan, cheapest, within_shares
from gearpc_mcp.tools.chips import chip_maker
from gearpc_mcp.tools.customer import authorization, refusals
from gearpc_mcp.tools.products import brand_id, summary

VIETNAM = timezone(timedelta(hours=7))
MAX_VERSIONS_COMPARED = 3
MAX_VERSIONS_LISTED = 20
MAX_PARTS = 9
MAX_KITS = 4

SlotName = Literal["cpu", "mainboard", "ram", "gpu", "ssd", "hdd", "psu", "case", "cooler"]
SLOTS = frozenset(get_args(SlotName))

Need = Literal[
    "office",
    "coding",
    "data_vm",
    "gaming_esports",
    "gaming_aaa",
    "design_2d",
    "video_editing",
    "render_3d",
    "cad",
    "streaming",
    "ai",
]
RESOLUTIONS = {"1080p": "FHD", "1440p": "QHD", "4k": "UHD"}

NOTHING_FITS = (
    "No build. Tell the customer that this budget is not enough and what minimum_budget is, then ask"
    " whether to raise the budget or drop a need or a chosen part."
)
NOTHING_FITS_AT_ANY_PRICE = (
    "No build at any price, so do not suggest a higher budget: the chosen or owned parts do not fit together"
    " or do not suit the needs. Ask the customer which of them may change."
)
TOO_LITTLE_KNOWN = (
    " Or too little is known about the owned part: for a graphics card without power_watts, ask for its rated"
    " power, record it and try again."
)
ONLY_ACCESSORIES = (
    "No build: the budget does not even cover the accessories. Ask which of them can be left out."
)
NEEDS_LEFT_OUT = (
    "The budget only covers the main needs. Say which needs are left out and that minimum_budget covers them"
    " all."
)


class OwnedPart(BaseModel):
    """A part the customer has that the shop does not sell. Whatever is unknown stays out."""

    part_type: SlotName
    name: Annotated[str, Field(max_length=200)]
    gpu_chip: str | None = None
    vram_gb: int | None = None
    length_mm: int | None = None
    power_watts: int | None = None
    socket: str | None = None
    ram_type: str | None = None
    capacity_gb: int | None = None
    wattage: int | None = None


class BuildPart(BaseModel):
    part_type: str
    product_id: UUID | None
    variant_id: UUID | None
    name: str
    quantity: int
    unit_price: int
    current_unit_price: int | None
    owned: bool
    available: bool


class Build(BaseModel):
    build_id: UUID
    version_id: UUID
    version: int
    kind: str | None = Field(description="Why it is proposed. Null for a version the customer edited.")
    budget: int
    total_price: int
    current_total_price: int | None
    over_budget_by: int | None
    available: bool
    verdict: str
    score: float | None
    parts: list[BuildPart]
    checks: list[str] = Field(description="What the customer must be told about how the parts fit.")


class BuildResult(BaseModel):
    builds: list[Build]
    unmet_needs: list[str] = []
    below_minimum: list[str] = Field(
        default=[], description="Parts the customer decided on that are too weak for the needs."
    )
    minimum_budget: int | None = Field(default=None, description="With the accessories.")
    accessories: list[AccessoryPick] = Field(
        default=[], description="Bought from the same budget, besides the parts of the builds."
    )
    ignored: list[str] = []
    hint: str | None = None


class VersionSummary(BaseModel):
    version: int
    kind: str | None
    origin: str
    budget: int
    main_needs: list[str]
    total_price: int
    verdict: str


class SeveralBuilds(BaseModel):
    builds: list[Build] = []
    versions: list[VersionSummary] = []


class SavedBuild(BaseModel):
    number: int
    name: str | None = Field(description="What the customer calls it.")
    build_id: UUID
    version: int
    saved_on: str
    budget: int
    main_needs: list[str]
    total_price: int


class SavedBuilds(BaseModel):
    saved: list[SavedBuild] = []
    builds: list[Build] = []


class CompatibilityResult(BaseModel):
    verdict: str
    missing_parts: list[str]
    checks: list[str]


@dataclass(frozen=True)
class _Part:
    slot: str
    product_id: str
    name: str
    variant_id: str
    capacity_gb: int | None


def register(server: MCPServer, catalog: Catalog, builds: Builds) -> None:
    @server.tool()
    async def build_pc(
        ctx: Context[Any, Any],
        idempotency_key: UUID,
        budget: Annotated[int, Field(ge=1)],
        main_needs: Annotated[list[Need], Field(min_length=1)],
        secondary_needs: list[Need] | None = None,
        resolution: Literal["1080p", "1440p", "4k"] | None = None,
        heavy_ai: bool = False,
        chosen_product_ids: list[UUID] | None = None,
        owned_product_ids: list[UUID] | None = None,
        owned_parts: list[OwnedPart] | None = None,
        brands: dict[SlotName, str] | None = None,
        min_ram_gb: int | None = None,
        min_ssd_gb: int | None = None,
        accessories: list[Accessory] | None = None,
        build_id: UUID | None = None,
        version: int | None = None,
    ) -> BuildResult:
        """Build a complete PC within the budget from parts in stock, checked for compatibility: one
        recommended build and up to two alternatives with another trade-off. It uses what update_requirements
        recorded: budget, needs, screen, RAM and drive size, chosen and owned parts, brands, and the
        accessories the budget must also pay for, which it picks as well.
        So record first, in the same step if the customer just said it, and call this again when one of those
        changes. Never pick the parts of a whole PC yourself."""
        async with refusals("build_pc"):
            chosen, others = await _parts(catalog, chosen_product_ids or [], to_buy=True)
            owned, owned_others = await _parts(catalog, owned_product_ids or [], to_buy=False)
            wanted = list(dict.fromkeys(accessories or []))
            own_choice = _chosen_accessories(others, wanted)
            taken = {str(pick.id) for pick in own_choice.values()}
            not_parts = [other["name"] for other in others if other["id"] not in taken]
            not_parts_either = [other["name"] for other in owned_others]
            # The builder picks one drive and never a hard disk.
            ignored = [*not_parts, *not_parts_either, *(p.name for p in (*chosen, *owned) if p.slot == "hdd")]
            chosen = [part for part in chosen if part.slot != "hdd"]
            owned = [part for part in owned if part.slot != "hdd"]
            own_other = [part for part in owned_parts or [] if part.part_type != "hdd"]
            _one_per_slot([*(part.slot for part in (*chosen, *owned)), *(p.part_type for p in own_other)])
            # AMD or NVIDIA of a card is its chip, on cards of many brands.
            gpu_maker = chip_maker((brands or {}).get("gpu", ""))
            wishes = {
                "mainNeeds": [need.upper() for need in main_needs],
                "secondaryNeeds": [need.upper() for need in secondary_needs or []],
                "resolution": RESOLUTIONS[resolution] if resolution else None,
                "heavyAi": heavy_ai,
                "chosenParts": {part.slot.upper(): part.variant_id for part in chosen},
                "ownedParts": {part.slot.upper(): {"variantId": part.variant_id} for part in owned}
                | {part.part_type.upper(): _described(part) for part in own_other},
                "brands": await _brand_ids(
                    catalog,
                    {slot: name for slot, name in (brands or {}).items() if slot != "gpu" or not gpu_maker},
                ),
                "gpuMaker": gpu_maker,
                "minRamGb": min_ram_gb,
                "minSsdGb": min_ssd_gb,
            }
            # A game is assumed to be played in 1080p, and then a sharper screen would not suit the card.
            screen = resolution or ("1080p" if {"gaming_aaa", "gaming_esports"} & {*main_needs} else None)
            # A build nobody kept is deleted after a while; then this simply starts a new one.
            source = (
                await _find_version(builds, build_id, version, authorization(ctx))
                if build_id and version
                else None
            )

            async def suggest(plan: Plan, key: UUID) -> dict[str, Any]:
                if plan.total >= budget:
                    raise ToolError(ONLY_ACCESSORIES)
                body = {"idempotencyKey": str(key), "wishes": {**wishes, "budget": budget - plan.total}}
                if source:
                    return await builds.suggest_again(source, body, authorization(ctx))
                return await builds.create(body, authorization(ctx))

            plan = await within_shares(catalog, wanted, budget, screen, own_choice)
            answer = await suggest(plan, idempotency_key)
            if wanted and not answer["versions"]:
                # The PC comes first: with the cheapest accessories the money may be enough.
                least = await cheapest(catalog, wanted, screen, own_choice)
                if least.total < plan.total:
                    plan = least
                    answer = await suggest(plan, uuid5(idempotency_key, "cheapest accessories"))
        return _to_result(answer, ignored, plan, knows_little=bool(own_other))

    @server.tool()
    async def change_build(
        ctx: Context[Any, Any],
        idempotency_key: UUID,
        build_id: UUID,
        version: Annotated[
            int | None, Field(ge=1, description="The version to start from. Null: the one under discussion.")
        ] = None,
        product_ids: Annotated[
            list[UUID] | None,
            Field(
                max_length=MAX_PARTS,
                description="New parts. Each takes the place of the part of its kind, the others stay.",
            ),
        ] = None,
        ram_gb: Annotated[
            int | None,
            Field(ge=1, description="Only with a RAM product: how much RAM the PC should have in total."),
        ] = None,
        remove: Annotated[list[SlotName] | None, Field(description="Kinds of part to leave out.")] = None,
    ) -> BuildResult:
        """Swap one part of a build for a product the customer wants, or add or remove parts, and keep the
        rest. Find the product first. The result is a new version; the old one stays. If the parts do not
        fit, nothing changes and the reason is returned. When the customer wants more RAM or a bigger drive
        without naming a product, or changes the budget or a need, use build_pc instead."""
        async with refusals("change_build"):
            if version is None:
                raise ToolError("Which version should change?")
            parts, not_parts = await _parts(catalog, product_ids or [], to_buy=True)
            if not_parts:
                raise ToolError(_not_inside(not_parts))
            if not parts and not remove:
                raise ToolError("Give at least one new part or one kind of part to remove.")
            _one_per_slot([part.slot for part in parts] + list(remove or []))
            source = await _version_id(builds, build_id, version, authorization(ctx))
            current = await builds.version(source, authorization(ctx))
            # A part that is there already stays as it is. The LLM likes to send it along, which would reset
            # its quantity.
            kept = {part["productId"] for part in current["parts"]}
            parts = [part for part in parts if part.product_id not in kept or (part.slot == "ram" and ram_gb)]
            if not parts and not remove:
                raise ToolError("Nothing to change: the build already has these parts.")
            body = {
                "idempotencyKey": str(idempotency_key),
                "changes": {
                    part.slot.upper(): {
                        "variantId": part.variant_id,
                        "quantity": _kits(part, ram_gb) if part.slot == "ram" else 1,
                    }
                    for part in parts
                },
                "removedSlots": [slot.upper() for slot in remove or []],
            }
            changed = await builds.edit(source, body, authorization(ctx))
        return BuildResult(builds=[_to_build(changed)])

    @server.tool()
    async def choose_build(
        ctx: Context[Any, Any],
        build_id: UUID,
        version: Annotated[int, Field(ge=1)],
    ) -> BuildResult:
        """Make another version the one under discussion: the customer picks an alternative or goes back to an
        older version. Returns it with today's price and stock."""
        async with refusals("choose_build"):
            id_ = await _version_id(builds, build_id, version, authorization(ctx))
            return BuildResult(builds=[_to_build(await builds.version(id_, authorization(ctx)))])

    @server.tool()
    async def get_builds(
        ctx: Context[Any, Any],
        build_id: UUID,
        versions: Annotated[
            list[int] | None,
            Field(
                max_length=MAX_VERSIONS_COMPARED,
                description="Up to 3 version numbers to read in full, for example to compare them."
                " Null: a short list of the latest versions.",
            ),
        ] = None,
    ) -> SeveralBuilds:
        """Read the versions of this conversation's PC build again, with today's prices and stock. Changes
        nothing."""
        async with refusals("get_builds"):
            if not versions:
                page = await builds.versions(build_id, 0, authorization(ctx))
                return SeveralBuilds(
                    versions=[_to_summary(item) for item in page["content"][:MAX_VERSIONS_LISTED]]
                )
            ids = [await _version_id(builds, build_id, no, authorization(ctx)) for no in versions]
            found = await asyncio.gather(*(builds.version(id_, authorization(ctx)) for id_ in ids))
            return SeveralBuilds(builds=[_to_build(item) for item in found])

    @server.tool()
    async def get_saved_builds(
        ctx: Context[Any, Any],
        open_number: Annotated[
            int | None,
            Field(ge=1, description="The number of the build to open. Null: the list of all."),
        ] = None,
    ) -> SavedBuilds:
        """The PCs this customer saved, also in earlier conversations; number 1 was saved last. The only way
        to know whether a build is saved. Open one to show, change or buy it: it becomes the build under
        discussion."""
        async with refusals("get_saved_builds"):
            page = await builds.saved(authorization(ctx))
            saved = [_to_saved(no, item) for no, item in enumerate(page["content"], 1)]
            if open_number is None:
                return SavedBuilds(saved=saved)
            if open_number > len(saved):
                raise ToolError(f"There is no number {open_number}: the customer has {len(saved)} saved.")
            version_id = UUID(page["content"][open_number - 1]["version"]["id"])
            opened = await builds.version(version_id, authorization(ctx))
            return SavedBuilds(saved=[saved[open_number - 1]], builds=[_to_build(opened)])

    @server.tool()
    async def check_compatibility(
        product_ids: Annotated[list[UUID], Field(min_length=2, max_length=MAX_PARTS)],
        ram_kits: Annotated[int, Field(ge=1, le=MAX_KITS, description="How many of the RAM product.")] = 1,
    ) -> CompatibilityResult:
        """Check whether PC parts from this shop work together, when the customer picks parts themselves. At
        most one product of each kind. A build from build_pc or change_build is already checked."""
        async with refusals("check_compatibility"):
            parts, not_parts = await _parts(catalog, product_ids, to_buy=False)
            if not_parts:
                raise ToolError(_not_inside(not_parts))
            _one_per_slot([part.slot for part in parts])
            answer = await builds.check(
                {
                    "slots": {part.slot.upper(): part.variant_id for part in parts},
                    "quantities": {"RAM": ram_kits} if any(part.slot == "ram" for part in parts) else {},
                }
            )
        return CompatibilityResult(
            verdict=answer["verdict"].lower(),
            missing_parts=[slot.lower() for slot in answer["missing_parts"]],
            checks=_checks(answer),
        )


def _not_inside(products: list[dict[str, Any]]) -> str:
    return f"Not a part that goes inside a PC: {', '.join(product['name'] for product in products)}"


def _chosen_accessories(
    products: list[dict[str, Any]], wanted: list[Accessory]
) -> dict[Accessory, AccessoryPick]:
    """Of each wanted kind the product the customer decided on, the last one if they changed their mind."""
    chosen = {}
    for product in products:
        for kind in wanted:
            if (product["hardwareType"] or "").lower() == kind:
                pick = AccessoryPick(kind=kind, **summary(product).model_dump())
                if not pick.in_stock or not pick.price_from:
                    raise ToolError(f"{pick.name} cannot be bought now. Offer another one.")
                chosen[kind] = pick
    return chosen


async def _parts(
    catalog: Catalog, ids: list[UUID], *, to_buy: bool
) -> tuple[list[_Part], list[dict[str, Any]]]:
    """The products with their slot, and those that have none, such as a monitor."""
    unique = list(dict.fromkeys(ids))
    parts, others = [], []
    for product in await asyncio.gather(*(catalog.product(id_) for id_ in unique)):
        if product is None:
            raise ToolError("One of these products is no longer sold. Search again.")
        slot = (product["hardwareType"] or "").lower()
        if slot not in SLOTS:
            others.append(product)
            continue
        variants = [
            variant
            for variant in product["variants"]
            if variant["status"] == "ACTIVE" and (not to_buy or (variant["price"] and variant["quantity"]))
        ]
        if not variants:
            raise ToolError(f"{product['name']} cannot be bought now. Offer another one.")
        cheapest = min(variants, key=lambda variant: variant["price"] or 0)
        capacity = (product["specifications"] or {}).get("capacity_gb")
        parts.append(_Part(slot, product["id"], product["name"], cheapest["id"], capacity))
    return parts, others


def _kits(ram: _Part, wanted_gb: int | None) -> int:
    """How many of the product make the wanted total; the LLM is not good at this."""
    if wanted_gb is None:
        raise ToolError("Also give ram_gb: how much RAM the PC should have in total.")
    if not ram.capacity_gb or wanted_gb % ram.capacity_gb or wanted_gb // ram.capacity_gb > MAX_KITS:
        size = f"{ram.capacity_gb}GB" if ram.capacity_gb else "an unknown amount"
        raise ToolError(
            f"{ram.name} is {size} per product and cannot make {wanted_gb}GB. Choose another one."
        )
    return wanted_gb // ram.capacity_gb


def _one_per_slot(slots: list[str]) -> None:
    twice = sorted({slot for slot in slots if slots.count(slot) > 1})
    if twice:
        raise ToolError(f"More than one part for: {', '.join(twice)}. Ask the customer which one to use.")


async def _brand_ids(catalog: Catalog, brands: dict[SlotName, str]) -> dict[str, str]:
    found = {}
    for slot, name in brands.items():
        category_id = await catalog.category_id(slot.upper())
        found[slot.upper()] = await brand_id(catalog, name, category_id)
    return found


def _described(part: OwnedPart) -> dict[str, Any]:
    specifications = {
        "gpu_chip": part.gpu_chip,
        "vram_gb": part.vram_gb,
        "gpu_length_mm": part.length_mm,
        "tdp_watts": part.power_watts,
        "socket": part.socket,
        "ram_type": part.ram_type,
        "capacity_gb": part.capacity_gb,
        "wattage": part.wattage,
    }
    return {
        "name": part.name,
        "specifications": {key: value for key, value in specifications.items() if value is not None},
    }


async def _version_id(builds: Builds, build_id: UUID, version: int, authorization: str | None) -> UUID:
    found = await _find_version(builds, build_id, version, authorization)
    if found is None:
        raise ToolError(f"There is no version {version}. Call get_builds to see which there are.")
    return found


async def _find_version(
    builds: Builds, build_id: UUID, version: int, authorization: str | None
) -> UUID | None:
    page_no = 0
    while True:
        page = await builds.versions(build_id, page_no, authorization)
        for item in page["content"]:
            if item["versionNo"] == version:
                return UUID(item["id"])
        if page["last"]:
            return None
        page_no += 1


def _to_result(answer: dict[str, Any], ignored: list[str], plan: Plan, *, knows_little: bool) -> BuildResult:
    notes = answer["notes"]
    minimum = notes["minimumBudget"]
    hint = None
    if not answer["versions"]:
        hint = NOTHING_FITS if minimum else NOTHING_FITS_AT_ANY_PRICE
        if knows_little and not minimum:
            hint += TOO_LITTLE_KNOWN
    elif notes["unmetNeeds"]:
        hint = NEEDS_LEFT_OUT
    return BuildResult(
        builds=[_to_build(version) for version in answer["versions"]],
        unmet_needs=[need.lower() for need in notes["unmetNeeds"]],
        below_minimum=[slot.lower() for slot in notes["belowMinimum"]],
        minimum_budget=minimum + plan.total if minimum else None,
        accessories=plan.picks if answer["versions"] else [],
        ignored=[f"{name}: not part of the build" for name in ignored],
        hint=hint,
    )


def _to_build(answer: dict[str, Any]) -> Build:
    version = answer["version"]
    return Build(
        build_id=version["buildId"],
        version_id=version["id"],
        version=version["versionNo"],
        kind=version["kind"].lower() if version["kind"] else None,
        budget=version["budget"],
        total_price=answer["totalPrice"],
        current_total_price=answer["currentTotalPrice"],
        over_budget_by=max(answer["totalPrice"] - version["budget"], 0) or None,
        available=answer["available"],
        verdict=version["verdict"].lower(),
        score=version["score"],
        parts=[
            BuildPart(
                part_type=part["slot"].lower(),
                product_id=part["productId"],
                variant_id=part["variantId"],
                name=part["name"],
                quantity=part["quantity"],
                unit_price=part["unitPrice"],
                current_unit_price=part["currentUnitPrice"],
                owned=part["use"] == "OWNED",
                available=part["available"],
            )
            for part in answer["parts"]
        ],
        checks=_checks(answer["compatibility"]),
    )


def _to_summary(version: dict[str, Any]) -> VersionSummary:
    return VersionSummary(
        version=version["versionNo"],
        kind=version["kind"].lower() if version["kind"] else None,
        origin=version["origin"].lower(),
        budget=version["budget"],
        main_needs=[need.lower() for need in version["mainNeeds"]],
        total_price=version["totalPrice"],
        verdict=version["verdict"].lower(),
    )


def _to_saved(number: int, item: dict[str, Any]) -> SavedBuild:
    version = item["version"]
    return SavedBuild(
        number=number,
        name=item["name"],
        build_id=version["buildId"],
        version=version["versionNo"],
        saved_on=datetime.fromisoformat(item["savedAt"]).astimezone(VIETNAM).date().isoformat(),
        budget=version["budget"],
        main_needs=[need.lower() for need in version["mainNeeds"]],
        total_price=version["totalPrice"],
    )


def _checks(compatibility: dict[str, Any]) -> list[str]:
    """Only what is not simply fine."""
    return [
        " ".join(text for text in (f"{result['status']}:", result["message"], result["suggestion"]) if text)
        for result in compatibility["results"]
        if result["status"] != "OK"
    ]
