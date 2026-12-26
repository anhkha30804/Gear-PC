"""What an answer may be based on: what the tools returned in this turn, and what the customer said."""

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

# Amounts as people and the LLM write them. The first is exact, the second rounded.
_EXACT = re.compile(r"(?<![\d.,])\d{1,3}(?:[.,]\d{3})+(?![\d.,]*\d)(?=\s*(?:đ|₫|vnđ|vnd|dong|đồng)|\b)", re.I)
_CURRENCY = re.compile(r"\s*(?:đ|₫|vnđ|vnd|dong|đồng)", re.IGNORECASE)
_MILLIONS = re.compile(
    r"(?<![\d.,])(\d{1,4}(?:[.,]\d{1,3})?)\s*(?:triệu|tr|million|củ|m)(?![^\W\d]|/)\s*(\d{1,3}(?!\d|\s*(?:bộ|cái|con|chiếc|máy|món)))?",
    re.IGNORECASE,
)
MILLION = 1_000_000

NUMBER = r"\d+(?:[.,]\d+)*"
_QUANTITY = re.compile(
    rf"(?<![\w.,/-])({NUMBER})\s*-?\s*"
    r"(gb|tb|mb|ghz|mhz|mt/s|mm|w|watts?|hz|inch(?:es)?|-?bit|ms|nits?|nhân|cores?|luồng|threads?|tháng|months?|năm|years?)"
    r"(?![\w/])",
    re.IGNORECASE,
)
# The unit each is compared in, and how many of those it is.
_UNITS: dict[str, tuple[str, float]] = {
    "gb": ("gb", 1),
    "tb": ("gb", 1000),
    "mb": ("mb", 1),
    "ghz": ("mhz", 1000),
    "mhz": ("mhz", 1),
    "mt/s": ("mhz", 1),
    "mm": ("mm", 1),
    "w": ("w", 1),
    "watt": ("w", 1),
    "hz": ("hz", 1),
    "inch": ("inch", 1),
    "inche": ("inch", 1),
    "bit": ("bit", 1),
    "-bit": ("bit", 1),
    "m": ("ms", 1),
    "ms": ("ms", 1),
    "nit": ("nits", 1),
    "nits": ("nits", 1),
    "nhân": ("cores", 1),
    "core": ("cores", 1),
    "luồng": ("threads", 1),
    "thread": ("threads", 1),
    "tháng": ("months", 1),
    "month": ("months", 1),
    "năm": ("months", 12),
    "year": ("months", 12),
}
# The shop's own field names end in their unit.
_KEYS = (
    ("_gb", "gb"),
    ("_mb", "mb"),
    ("_ghz", "ghz"),
    ("_mhz", "mhz"),
    ("_mm", "mm"),
    ("_watts", "w"),
    ("_w", "w"),
    ("wattage", "w"),
    ("_hz", "hz"),
    ("_inch", "inch"),
    ("_bit", "bit"),
    ("_ms", "ms"),
    ("_nits", "nits"),
    ("cores", "nhân"),
    ("threads", "luồng"),
    ("_months", "tháng"),
)
_DIFFERENCES = frozenset({"price_compared", "over_budget_by", "budget_left"})
_MONEY_KEY = re.compile(r"price|total|budget")
_CORES_BY_LETTER = re.compile(r"(?<!\w)(\d+)\s*C\s*/\s*(\d+)\s*T(?!\w)", re.IGNORECASE)


@dataclass(frozen=True)
class Quantity:
    unit: str
    value: float


@dataclass
class Facts:
    """What this turn's tools said about one product."""

    amounts: set[int] = field(default_factory=set)
    quantities: set[Quantity] = field(default_factory=set)
    stocks: set[int] = field(default_factory=set)
    in_stock: bool | None = None
    # With specifications. Without, a number that is missing here may still be right.
    complete: bool = False


@dataclass
class Evidence:
    products: dict[str, Facts] = field(default_factory=dict)
    # The totals of each build, by its number.
    builds: dict[int, set[int]] = field(default_factory=dict)
    # Whether each build, or under None the parts that were compared, is confirmed to fit.
    fits: dict[int | None, bool] = field(default_factory=dict)
    # Not about one product: totals, differences, what a check says, the customer's own words.
    amounts: set[int] = field(default_factory=set)
    quantities: set[Quantity] = field(default_factory=set)
    # From each build to another one or to the budget, by its number.
    differences: dict[int, set[int]] = field(default_factory=dict)
    # What the customer named: the budget, and other limits.
    asked: set[int] = field(default_factory=set)
    # Tools that answered, by name.
    called: set[str] = field(default_factory=set)
    cart_is_empty: bool = False
    text: str = ""

    def every_amount(self) -> set[int]:
        return self.amounts.union(
            *self.differences.values(),
            *self.builds.values(),
            *(facts.amounts for facts in self.products.values()),
        )


def collect(
    results: Iterable[tuple[str, str]],
    said_by_customer: Iterable[str],
    known_names: Iterable[str] = (),
    recorded: Sequence[Mapping[str, Any]] = (),
) -> Evidence:
    """`results`: the name of each tool called in this turn and what the LLM read of its answer.
    `known_names`: products of earlier turns, about which nothing is confirmed yet.
    `recorded`: what the code kept itself, such as the budget and the cards with a button."""
    evidence = Evidence(products={name: Facts() for name in known_names})
    for text in said_by_customer:
        evidence.asked |= amounts_in(text)
        evidence.quantities |= set(quantities_in(text))
    for name, text in results:
        evidence.text += f"\n{text.casefold()}"
        try:
            data = json.loads(text)
        except ValueError:
            # Not data: a confirmation, or what went wrong.
            evidence.amounts |= amounts_in(text)
            continue
        evidence.called.add(name)
        _read(evidence, data, None)
        if name == "get_cart" and isinstance(data.get("cart"), str):
            evidence.cart_is_empty = True
    for record in recorded:
        _read(evidence, record, None)
        if isinstance(record.get("budget"), int):
            evidence.asked.add(record["budget"])
    evidence.amounts |= evidence.asked
    return evidence


def add_products(evidence: Evidence, products: Iterable[Mapping[str, Any]]) -> None:
    """Products as get_products returned them, looked up to verify an answer."""
    for product in products:
        _read(evidence, product, None)


def amounts_in(text: str) -> set[int]:
    return {amount for amount, _ in exact_amounts(text)} | {amount for amount, _, _ in rounded_amounts(text)}


def exact_amounts(text: str) -> list[tuple[int, re.Match[str]]]:
    found = []
    for match in _EXACT.finditer(text):
        amount = int(re.sub(r"\D", "", match[0]))
        # Shorter numbers with a dot are also decimals and clock speeds, so those need the currency.
        if amount >= MILLION or (amount >= 1000 and _CURRENCY.match(text, match.end())):
            found.append((amount, match))
    return found


def rounded_amounts(text: str) -> list[tuple[int, int, re.Match[str]]]:
    """Amounts in millions, each with how far off the exact one may be."""
    found = []
    for match in _MILLIONS.finditer(text):
        whole, _, decimals = match[1].replace(",", ".").partition(".")
        # "9 triệu 5" and "9tr5" are 9.5 million.
        decimals = decimals or match[2] or ""
        amount = int(whole) * MILLION + int(decimals.ljust(6, "0")[:6] or 0)
        found.append((amount, MILLION // 10 ** len(decimals), match))
    return found


def quantities_in(text: str) -> list[Quantity]:
    found = [quantity for quantity, _ in quantity_matches(text)]
    for match in _CORES_BY_LETTER.finditer(text):
        found += [Quantity("cores", float(match[1])), Quantity("threads", float(match[2]))]
    return found


def quantity_matches(text: str) -> list[tuple[Quantity, re.Match[str]]]:
    found = []
    for match in _QUANTITY.finditer(text):
        unit, factor = _UNITS[
            match[2].lower() if match[2].lower() in _UNITS else match[2].lower().rstrip("s")
        ]
        found.append((Quantity(unit, round(_number(match[1], unit) * factor, 2)), match))
    return found


def _number(text: str, unit: str) -> float:
    # 1.455 MHz is a thousand and something; 1.455 GHz never occurs with three decimals.
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", text) and unit in ("mhz", "w", "gb"):
        return float(re.sub(r"\D", "", text))
    return float(text.replace(",", ".").replace("..", ".")) if text.count(".") + text.count(",") < 2 else 0


def _read(evidence: Evidence, value: Any, owner: Facts | set[int] | None, key: str = "") -> None:
    """Walks through a tool's data. `owner`: the product or the build that a value belongs to."""
    if isinstance(value, dict):
        version = value.get("version")
        if isinstance(value.get("name"), str) and "version" not in value:
            owner = _product(evidence, value)
        elif isinstance(version, int):
            owner = evidence.builds.setdefault(version, set())
        # "Parts are missing" says nothing about those that are there.
        if isinstance(fit := value.get("fit"), str) and "missing" not in fit:
            confirmed = "confirmed to work" in fit and not fit.startswith("NOT")
            evidence.fits[version if isinstance(version, int) else None] = confirmed
        if isinstance(version, int):
            for name in _DIFFERENCES & value.keys():
                amounts = {value[name]} if isinstance(value[name], int) else amounts_in(str(value[name]))
                evidence.differences.setdefault(version, set()).update(amounts)
        for name, item in value.items():
            if name in _DIFFERENCES:
                continue
            _read(evidence, item, owner, name)
    elif isinstance(value, list):
        for item in value:
            _read(evidence, item, owner, key)
    elif isinstance(value, str):
        _keep(evidence, owner, amounts_in(value), set(quantities_in(value)))
        if number := re.fullmatch(NUMBER, value.strip()):
            _keep(evidence, owner, set(), _by_key(key, number[0]))
    elif isinstance(value, int | float) and not isinstance(value, bool):
        _keep(evidence, owner, {int(value)} if _MONEY_KEY.search(key) else set(), _by_key(key, str(value)))
        if key == "stock" and isinstance(owner, Facts):
            owner.stocks.add(int(value))


def _product(evidence: Evidence, value: Mapping[str, Any]) -> Facts:
    facts = evidence.products.setdefault(value["name"], Facts())
    if isinstance(value.get("in_stock"), bool):
        facts.in_stock = value["in_stock"]
    facts.complete = facts.complete or "specifications" in value
    times = value.get("quantity")
    if isinstance(times, int) and times > 1:
        # Two sticks of 16GB are 32GB.
        facts.quantities |= {
            Quantity("gb", quantity.value * times)
            for quantity in quantities_in(value["name"])
            if quantity.unit == "gb"
        }
    return facts


def _keep(
    evidence: Evidence, owner: Facts | set[int] | None, amounts: set[int], quantities: set[Quantity]
) -> None:
    if isinstance(owner, Facts):
        owner.amounts |= amounts
        owner.quantities |= quantities
        return
    (evidence.amounts if owner is None else owner).update(amounts)
    evidence.quantities |= quantities


def _by_key(key: str, number: str) -> set[Quantity]:
    unit = next((unit for ending, unit in _KEYS if key.endswith(ending)), None)
    if unit is None:
        return set()
    name, factor = _UNITS[unit]
    return {Quantity(name, round(float(number) * factor, 2))}
