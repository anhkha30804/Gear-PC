"""What the customer wants, kept for the whole conversation, however far back it was said."""

from collections.abc import Iterable
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from gearpc_agent.context.products import ProductBook, UnknownCodeError

MAX_ENTRIES = 10
# A smaller amount is a slip of the LLM, such as 20 for 20 million.
MIN_BUDGET = 100_000
MAX_BUDGET = 10_000_000_000
BUDGET = "budget"

# Not `type` aliases: those become schema references, which Gemini does not follow.
Entry = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Entries = Annotated[list[Entry], Field(max_length=MAX_ENTRIES)]


class InvalidPatchError(Exception):
    """The message is for the LLM: it says what to correct."""


class ChosenPart(BaseModel):
    """No price: it is looked up again whenever it matters."""

    id: UUID
    name: str


class Requirements(BaseModel):
    """Saved in the graph state. A new field needs a default, or older conversations cannot be read."""

    budget: int | None = None
    budget_for: str | None = None
    purposes: list[str] = []
    brands: list[str] = []
    other: list[str] = []
    parts: list[ChosenPart] = []


class RequirementsPatch(BaseModel):
    """The arguments of the tool. Null and empty mean "unchanged": LLMs fill in fields nobody spoke about."""

    model_config = ConfigDict(extra="forbid")

    budget: Annotated[
        int | None, Field(ge=MIN_BUDGET, le=MAX_BUDGET, description="The most the customer will pay, in VND.")
    ] = None
    budget_for: Annotated[
        Entry | None, Field(description="What the budget covers, such as 'whole PC' or 'graphics card'.")
    ] = None
    add_purposes: Annotated[
        Entries | None,
        Field(
            description="Uses the customer named, such as 'gaming: Valorant' or 'video editing'."
            " A product they look for is not a use."
        ),
    ] = None
    add_brands: Annotated[
        Entries | None,
        Field(description="Preferred or unwanted brands to add, such as 'CPU: AMD' or 'no Asus'."),
    ] = None
    add_other: Annotated[
        Entries | None,
        Field(description="Other firm conditions to add, such as 'white case' or 'already owns a 650W PSU'."),
    ] = None
    choose_parts: Annotated[
        Entries | None, Field(description="Codes, such as p1, of products the customer decided to take.")
    ] = None
    remove: Annotated[
        Entries | None,
        Field(
            description="What the customer dropped or replaced: 'budget', the code of a chosen part, or the"
            " exact text of an entry under purposes, brands or other."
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
    changed.purposes = _merged(changed.purposes, patch.add_purposes)
    changed.brands = _merged(changed.brands, patch.add_brands)
    changed.other = _merged(changed.other, patch.add_other)
    for code in patch.choose_parts or []:
        try:
            id_ = products.id_of(code)
        except UnknownCodeError as exc:
            raise InvalidPatchError(f"Nothing was recorded. There is no product code {code}.") from exc
        if all(part.id != id_ for part in changed.parts):
            changed.parts.append(ChosenPart(id=id_, name=products.names[id_]))
    if any(
        len(entries) > MAX_ENTRIES
        for entries in (changed.purposes, changed.brands, changed.other, changed.parts)
    ):
        raise InvalidPatchError(
            f"Nothing was recorded. At most {MAX_ENTRIES} entries of each kind; remove some."
        )
    return changed


def describe(requirements: Requirements, products: ProductBook) -> str:
    """For the LLM. Empty when nothing is known. The chosen parts must be in `products`."""
    lines = []
    if requirements.budget is not None:
        covers = f" for {requirements.budget_for}" if requirements.budget_for else ""
        lines.append(f"Budget: at most {requirements.budget} VND{covers}")
    for title, entries in (
        ("Purposes", requirements.purposes),
        ("Brands", requirements.brands),
        ("Other", requirements.other),
        (
            "Chosen parts, prices to be looked up again",
            [f"{products.code_of(part.id)} = {part.name}" for part in requirements.parts],
        ),
    ):
        if entries:
            lines.append(f"{title}: {'; '.join(entries)}")
    return "\n".join(lines)


def _remove(requirements: Requirements, entry: str, products: ProductBook) -> None:
    if entry.casefold() == BUDGET:
        requirements.budget = requirements.budget_for = None
        return
    for entries in (requirements.purposes, requirements.brands, requirements.other):
        for known in entries:
            if known.casefold() == entry.casefold():
                entries.remove(known)
                return
    for part in requirements.parts:
        if entry.casefold() in (products.code_of(part.id), part.name.casefold()):
            requirements.parts.remove(part)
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
