"""Products as the LLM sees them: under a short code such as p1, because it miscopies the shop's long ids."""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

# The tool argument that carries product ids.
IDS_ARGUMENT = "product_ids"
MAX_SKIPPED_WORDS = 3
MIN_NAME_WORDS = 4
# Lower case only: "Crucial P3" is a product.
_CODE = re.compile(
    r"[ ]?[(\[]p(?P<bracketed>\d{1,3})[)\]]|\bp(?P<label>\d{1,3}) ?[=:] ?|\bp(?P<bare>\d{1,3})\b"
)
# For the customer's screen only; the LLM gets no use from them.
_HIDDEN_FIELDS = frozenset({"id", "slug", "image_url"})


class ProductCard(BaseModel):
    """What the shop returned about a product when it was looked up; never what the LLM wrote."""

    model_config = ConfigDict(frozen=True)

    id: UUID
    name: str
    slug: str
    image_url: str | None
    # VND. None: the shop has not published a price.
    price_from: int | None
    price_to: int | None
    in_stock: bool


class UnknownCodeError(Exception):
    """The LLM used a product code it was never given."""


@dataclass(frozen=True)
class ProductBook:
    """The codes given out while answering one turn, and the products looked up in it."""

    # By id. The first is p1, the second p2, and so on. Starts with the products of earlier turns.
    names: Mapping[UUID, str] = field(default_factory=dict)
    # Only from this turn: the price of an earlier one may have changed.
    cards: Mapping[UUID, ProductCard] = field(default_factory=dict)

    def with_ids(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """The LLM's arguments with codes turned back into ids."""
        if IDS_ARGUMENT not in arguments:
            return arguments
        codes = arguments[IDS_ARGUMENT]
        codes = codes if isinstance(codes, list) else [codes]
        return {**arguments, IDS_ARGUMENT: [str(self.id_of(str(code))) for code in codes]}

    def with_codes(self, data: dict[str, Any]) -> tuple["ProductBook", dict[str, Any]]:
        """A tool result for the LLM, and the book with the products in it."""
        products = data.get("products", [])
        cards = [ProductCard.model_validate(product) for product in products]
        book = replace(
            self,
            names={**self.names, **{card.id: card.name for card in cards}},
            cards={**self.cards, **{card.id: card for card in cards}},
        )
        shown = {**data, "products": [book._for_model(product) for product in products]}
        if "not_found" in data:
            shown["not_found"] = [book.code_of(UUID(str(id_))) for id_ in data["not_found"]]
        return book, shown

    def with_names(self, names: Mapping[UUID, str]) -> "ProductBook":
        """Gives codes to products that are known by name only, without making cards of them."""
        return replace(
            self, names={**self.names, **{id_: n for id_, n in names.items() if id_ not in self.names}}
        )

    def without_codes(self, text: str) -> str:
        """An answer for the customer. The LLM is told not to write codes, but sometimes does."""

        def replacement(match: re.Match[str]) -> str:
            number = int(match["bracketed"] or match["label"] or match["bare"])
            if not 1 <= number <= len(self.names):
                return match[0]
            return list(self.names.values())[number - 1] if match["bare"] else ""

        return _CODE.sub(replacement, text)

    def named_in(self, text: str) -> list[ProductCard]:
        """The products looked up in this turn that a text names, in the order it names them."""
        remaining = _normalise(text)
        first_seen: dict[UUID, int] = {}
        names = [(name, card.id) for card in self.cards.values() for name in self._names_of(card)]
        # Longest first, so that "RTX 5060 OC" is not found inside "RTX 5060 OC WHITE".
        for name, id_ in sorted(names, key=lambda item: len(item[0]), reverse=True):
            position = remaining.find(name)
            if position >= 0:
                first_seen[id_] = min(position, first_seen.get(id_, position))
                # Same length, so that later positions stay comparable.
                remaining = remaining.replace(name, "\x00" * len(name))
        return [self.cards[id_] for id_ in sorted(first_seen, key=lambda id_: first_seen[id_])]

    def _names_of(self, card: ProductCard) -> set[str]:
        """The full name, and the shorter ones the LLM tends to write if they fit no other product."""
        full = _normalise(card.name)
        others = [_normalise(other.name) for other in self.cards.values() if other.id != card.id]
        shorter = set()
        for name in (full, full.split("(")[0].strip()):
            words = name.split()
            # Without "Card màn hình" in front, or without the specifications in brackets at the end.
            for skipped in range(min(MAX_SKIPPED_WORDS, len(words) - MIN_NAME_WORDS) + 1):
                shorter.add(" ".join(words[skipped:]))
        return {full} | {name for name in shorter if not any(name in other for other in others)}

    def id_of(self, code: str) -> UUID:
        number = code.strip().lower().removeprefix("p")
        if not number.isdecimal() or not 1 <= int(number) <= len(self.names):
            raise UnknownCodeError(code)
        return list(self.names)[int(number) - 1]

    def code_of(self, id_: UUID) -> str:
        return f"p{list(self.names).index(id_) + 1}"

    def _for_model(self, product: dict[str, Any]) -> dict[str, Any]:
        shown = {key: value for key, value in product.items() if key not in _HIDDEN_FIELDS}
        if "variants" in shown:
            shown["variants"] = [
                {key: value for key, value in variant.items() if key != "id"} for variant in shown["variants"]
            ]
        return {"code": self.code_of(UUID(str(product["id"]))), **shown}


def describe_earlier(
    known: ProductBook, turns: Iterable[tuple[int, list[ProductCard]]]
) -> tuple[ProductBook, str]:
    """Adds the products of earlier turns to a book, with the text that tells the LLM their codes."""
    shown = [(turn_no, cards) for turn_no, cards in turns if cards]
    names = {card.id: card.name for _, cards in shown for card in cards}
    book = replace(known, names={**known.names, **names})
    if not shown:
        return book, ""
    lines = [f"{book.code_of(id_)} = {name}" for id_, name in names.items() if id_ not in known.names]
    lines += [
        f"Answer {turn_no} named, in this order: {', '.join(book.code_of(card.id) for card in cards)}"
        for turn_no, cards in shown
    ]
    return book, "\n".join(lines)


def schema_with_codes(schema: Any) -> Any:
    """A tool's parameters for the LLM: a code wherever the tool takes an id."""
    if isinstance(schema, dict):
        if schema.get("format") == "uuid":
            return {"type": "string", "description": "A product code, such as p1."}
        return {key: schema_with_codes(value) for key, value in schema.items()}
    if isinstance(schema, list):
        return [schema_with_codes(item) for item in schema]
    return schema


def _normalise(text: str) -> str:
    return " ".join(text.replace("*", " ").split()).casefold()
