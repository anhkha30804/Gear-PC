"""What the customer wants, kept for the whole conversation, however far back it was said."""

import re
from collections.abc import Iterable
from typing import Annotated, Any, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

from gearpc_agent.context.products import ProductBook, UnknownCodeError

MAX_ENTRIES = 10
# A smaller amount is a slip of the LLM, such as 20 for 20 million.
MIN_BUDGET = 100_000
MAX_BUDGET = 10_000_000_000
BUDGET = "budget"
# Removed by their own name.
SINGLE_VALUES = ("resolution", "ai_work", "min_ram_gb", "min_ssd_gb")

# Not `type` aliases: those become schema references, which Gemini does not follow.
Entry = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Entries = Annotated[list[Entry], Field(max_length=MAX_ENTRIES)]
# The shop's own codes: its backend knows what each one needs from a PC.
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
Resolution = Literal["1080p", "1440p", "4k"]
_GPU_CHIP = re.compile(
    r"\b(RTX|GTX|GT|RX|ARC)\s*([AB]?\d{3,4})\s*(TI SUPER|TI|SUPER|XTX|XT|GRE)?\b", re.IGNORECASE
)
AiWork = Literal["light", "heavy"]
Accessory = Literal["monitor", "keyboard", "mouse", "headset"]
PartType = Literal["cpu", "mainboard", "ram", "gpu", "ssd", "hdd", "psu", "case", "cooler"]


class InvalidPatchError(Exception):
    """The message is for the LLM: it says what to correct."""


class ChosenPart(BaseModel):
    """No price: it is looked up again whenever it matters."""

    id: UUID
    name: str


class OwnedPart(BaseModel):
    """A part the shop does not sell, with what the customer knows about it."""

    model_config = ConfigDict(extra="forbid")

    part_type: PartType
    name: Entry
    gpu_chip: Annotated[Entry | None, Field(description="Such as 'RTX 3060' or 'RX 6600 XT'.")] = None
    vram_gb: Annotated[int | None, Field(ge=1, le=256)] = None
    length_mm: Annotated[int | None, Field(ge=1, le=1000, description="Of a graphics card.")] = None
    power_watts: Annotated[
        int | None,
        Field(ge=1, le=1000, description="Rated power of a graphics card, only if the customer said it."),
    ] = None
    socket: Annotated[Entry | None, Field(description="Such as 'LGA1700' or 'AM4'.")] = None
    ram_type: Literal["DDR4", "DDR5"] | None = None
    capacity_gb: Annotated[int | None, Field(ge=1, le=100_000, description="Of RAM or a drive.")] = None
    wattage: Annotated[int | None, Field(ge=1, le=5_000, description="Of a power supply.")] = None

    @model_validator(mode="after")
    def _chip_from_name(self) -> Self:
        """The shop works out the power of a card from its chip, which the LLM often leaves in the name."""
        if self.part_type == "gpu" and not self.gpu_chip and (found := _GPU_CHIP.search(self.name)):
            self.gpu_chip = " ".join(word.upper() for word in found.groups() if word)
        return self


class Requirements(BaseModel):
    """Saved in the graph state. A new field needs a default, or older conversations cannot be read."""

    budget: int | None = None
    budget_for: str | None = None
    # What the budget pays for besides the parts inside the case.
    accessories: list[Accessory] = []
    main_needs: list[Need] = []
    secondary_needs: list[Need] = []
    resolution: Resolution | None = None
    ai_work: AiWork | None = None
    min_ram_gb: int | None = None
    min_ssd_gb: int | None = None
    brands: list[str] = []
    other: list[str] = []
    parts: list[ChosenPart] = []
    # Owned parts that the shop sells too, and those it does not.
    owned: list[ChosenPart] = []
    owned_elsewhere: list[OwnedPart] = []

    @model_validator(mode="before")
    @classmethod
    def _keep_older_purposes(cls, data: Any) -> Any:
        """Uses were free text before the shop's codes; the LLM can still read them as a condition."""
        if isinstance(data, dict) and data.get("purposes"):
            older = [f"use: {purpose}" for purpose in data["purposes"]]
            return {**data, "other": [*data.get("other", []), *older][:MAX_ENTRIES]}
        return data


class RequirementsPatch(BaseModel):
    """The arguments of the tool. Null and empty mean "unchanged": LLMs fill in fields nobody spoke about."""

    model_config = ConfigDict(extra="forbid")

    budget: Annotated[
        int | None, Field(ge=MIN_BUDGET, le=MAX_BUDGET, description="The most the customer will pay, in VND.")
    ] = None
    budget_for: Annotated[
        Entry | None, Field(description="What the budget covers, such as 'whole PC' or 'graphics card'.")
    ] = None
    add_accessories: Annotated[
        list[Accessory] | None,
        Field(
            description="Of a whole PC only: what the same budget must also pay for, if the customer wants it"
            " included, as in 'PC 30 triệu gồm màn hình, chuột phím': monitor, mouse, keyboard. Without it"
            " the whole budget goes to the parts inside the case."
        ),
    ] = None
    add_main_needs: Annotated[
        list[Need] | None,
        Field(
            description="What the customer said the PC is for, as codes. A budget alone"
            " names no use: leave this out and ask. All uses are main unless"
            " the customer calls one occasional. office: also study and web. data_vm: Docker, virtual"
            " machines, data processing. gaming_esports: light games such as Valorant, LoL, CS2."
            " gaming_aaa: heavy games such as Cyberpunk, Black Myth Wukong. design_2d: Photoshop,"
            " Illustrator. video_editing: Premiere, DaVinci. render_3d: Blender, Cinema 4D. cad: AutoCAD,"
            " SolidWorks, Revit. ai: training models, running LLMs, Stable Diffusion."
        ),
    ] = None
    add_secondary_needs: Annotated[
        list[Need] | None,
        Field(description="Uses the customer calls occasional: they only have to run. Same codes."),
    ] = None
    resolution: Annotated[
        Resolution | None, Field(description="Of the customer's screen, only if they said it.")
    ] = None
    ai_work: Annotated[
        AiWork | None,
        Field(description="heavy: large language models or long training. light: learning, small models."),
    ] = None
    min_ram_gb: Annotated[
        int | None, Field(ge=1, le=1_000, description="RAM the customer asked for, in total.")
    ] = None
    min_ssd_gb: Annotated[
        int | None, Field(ge=1, le=100_000, description="Drive the customer asked for; 1TB is 1000.")
    ] = None
    add_brands: Annotated[
        Entries | None,
        Field(
            description="Wanted brand per kind of part as 'type: brand', such as 'cpu: AMD' or"
            " 'mainboard: ASUS', types as in part_type. Anything else, such as 'no Asus', as it was said."
        ),
    ] = None
    add_other: Annotated[
        Entries | None,
        Field(
            description="Other firm conditions to add, such as 'white case' or 'quiet'. Never a"
            " product or a kind of part."
        ),
    ] = None
    choose_parts: Annotated[
        Entries | None, Field(description="Codes, such as p1, of products the customer decided to take.")
    ] = None
    own_products: Annotated[
        Entries | None,
        Field(
            description="Codes of products the customer already has at home and wants to keep using. Only for"
            " exactly this product; look it up first, also when it is out of stock."
        ),
    ] = None
    own_other_parts: Annotated[
        list[OwnedPart] | None,
        Field(
            max_length=MAX_ENTRIES,
            description="Parts the customer already has that the shop does not sell. Fill in only what they"
            " said or what the model name itself says; leave the rest out.",
        ),
    ] = None
    remove: Annotated[
        Entries | None,
        Field(
            description="What the customer dropped or replaced: 'budget', 'resolution',"
            " 'ai_work', 'min_ram_gb', 'min_ssd_gb', an accessory, the code of a need or"
            " of a chosen or owned part, the name of an owned part, or the exact text of an entry under"
            " brands or other."
        ),
    ] = None


def apply(requirements: Requirements, arguments: dict[str, Any], products: ProductBook) -> Requirements:
    """The changed requirements, or InvalidPatchError and no change at all."""
    try:
        patch = RequirementsPatch.model_validate(arguments)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        raise InvalidPatchError(f"Nothing was recorded. {problems}") from exc

    changed = requirements.model_copy(deep=True)
    for entry in patch.remove or []:
        _remove(changed, entry, products)
    if patch.budget is not None:
        changed.budget = patch.budget
    if patch.budget_for is not None:
        changed.budget_for = patch.budget_for
    changed.accessories += [new for new in patch.add_accessories or [] if new not in changed.accessories]
    _add_needs(changed, patch.add_main_needs, main=True)
    _add_needs(changed, patch.add_secondary_needs, main=False)
    for field in SINGLE_VALUES:
        if (value := getattr(patch, field)) is not None:
            setattr(changed, field, value)
    changed.brands = _merged(changed.brands, patch.add_brands)
    changed.other = _merged(changed.other, patch.add_other)
    _add_products(changed.parts, patch.choose_parts, products)
    _add_products(changed.owned, patch.own_products, products)
    for part in patch.own_other_parts or []:
        same = (known for known in changed.owned_elsewhere if known.name.casefold() == part.name.casefold())
        if known := next(same, None):
            changed.owned_elsewhere.remove(known)
        changed.owned_elsewhere.append(part)
    if any(
        len(entries) > MAX_ENTRIES
        for entries in (
            changed.brands,
            changed.other,
            changed.parts,
            changed.owned,
            changed.owned_elsewhere,
        )
    ):
        raise InvalidPatchError(
            f"Nothing was recorded. At most {MAX_ENTRIES} entries of each kind; remove some."
        )
    return changed


def describe(requirements: Requirements, products: ProductBook) -> str:
    """For the LLM. Empty when nothing is known. The chosen and owned parts must be in `products`."""
    lines = []
    if requirements.budget is not None:
        covers = f" for {requirements.budget_for}" if requirements.budget_for else ""
        lines.append(f"Budget: at most {requirements.budget} VND{covers}")
    for title, entries in (
        ("The budget also pays for", requirements.accessories),
        ("Main needs", requirements.main_needs),
        ("Secondary needs", requirements.secondary_needs),
        ("Screen", [requirements.resolution] if requirements.resolution else []),
        ("AI work", [requirements.ai_work] if requirements.ai_work else []),
        ("RAM", [f"at least {requirements.min_ram_gb}GB"] if requirements.min_ram_gb else []),
        ("Drive", [f"at least {requirements.min_ssd_gb}GB"] if requirements.min_ssd_gb else []),
        ("Brands", requirements.brands),
        ("Other", requirements.other),
        (
            "Chosen parts, prices to be looked up again",
            [f"{products.code_of(part.id)} = {part.name}" for part in requirements.parts],
        ),
        (
            "Already owns",
            [f"{products.code_of(part.id)} = {part.name}" for part in requirements.owned]
            + [_in_words(part) for part in requirements.owned_elsewhere],
        ),
    ):
        if entries:
            lines.append(f"{title}: {'; '.join(entries)}")
    return "\n".join(lines)


def _in_words(part: OwnedPart) -> str:
    facts = part.model_dump(exclude={"part_type", "name"}, exclude_none=True)
    known = "".join(f", {key} {value}" for key, value in facts.items())
    return f"{part.name} ({part.part_type}{known})"


def _add_needs(requirements: Requirements, needs: Iterable[Need] | None, *, main: bool) -> None:
    """A need is either main or secondary: naming it again moves it."""
    wanted, other = requirements.main_needs, requirements.secondary_needs
    if not main:
        wanted, other = other, wanted
    for need in needs or ():
        if need in other:
            other.remove(need)
        if need not in wanted:
            wanted.append(need)


def _add_products(known: list[ChosenPart], codes: Iterable[str] | None, products: ProductBook) -> None:
    for code in codes or ():
        try:
            id_ = products.id_of(code)
        except UnknownCodeError as exc:
            raise InvalidPatchError(f"Nothing was recorded. There is no product code {code}.") from exc
        if all(part.id != id_ for part in known):
            known.append(ChosenPart(id=id_, name=products.names[id_]))


def _remove(requirements: Requirements, entry: str, products: ProductBook) -> None:
    wanted = entry.casefold()
    if wanted == BUDGET:
        requirements.budget = requirements.budget_for = None
        return
    if wanted in SINGLE_VALUES:
        setattr(requirements, wanted, None)
        return
    texts: tuple[list[Any], ...] = (
        requirements.accessories,
        requirements.main_needs,
        requirements.secondary_needs,
        requirements.brands,
        requirements.other,
    )
    for entries in texts:
        for known in entries:
            if known.casefold() == wanted:
                entries.remove(known)
                return
    for parts in (requirements.parts, requirements.owned):
        for part in parts:
            if wanted in (products.code_of(part.id), part.name.casefold()):
                parts.remove(part)
                return
    for owned in requirements.owned_elsewhere:
        if owned.name.casefold() == wanted:
            requirements.owned_elsewhere.remove(owned)
            return
    current = describe(requirements, products) or "nothing"
    raise InvalidPatchError(
        f"Nothing was recorded. There is no entry {entry!r} to remove. Recorded:\n{current}"
    )


def _merged(known: list[str], added: Iterable[str] | None) -> list[str]:
    """Both, without repeating an entry that differs only in case."""
    seen = {entry.casefold() for entry in known}
    merged = list(known)
    for entry in added or ():
        if entry.casefold() not in seen:
            seen.add(entry.casefold())
            merged.append(entry)
    return merged
