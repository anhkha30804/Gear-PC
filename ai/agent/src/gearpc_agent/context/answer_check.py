"""Finds what an answer states without evidence. Plain comparison: no LLM judges another here."""

import re
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Literal

from gearpc_agent.context.evidence import (
    NUMBER,
    Evidence,
    Quantity,
    exact_amounts,
    quantity_matches,
    rounded_amounts,
)

type Code = Literal["price", "wrong_price", "spec", "stock", "benchmark", "fit", "done", "promotion"]

MIN_WORDS = 3
MAX_WORDS_TO_SIZE = 3
MAX_WORDS_TO_PRICE = 4
_WORD = re.compile(r"[^\W_]+")
# Words that say what kind of part something is, not which one.
_COMMON = frozenset(
    _WORD.findall(
        "card màn hình vga cpu ram ssd hdd ổ cứng mainboard main bo mạch chủ nguồn máy tính bộ tản nhiệt"
        " nước khí vỏ case thùng nhớ trong đồ họa gaming geforce radeon nvidia amd intel core ryzen nvme"
        " m 2 2280 pcie gen sata bus rgb argb black white đen trắng new tray box chính hãng socket lga am4"
        " am5 processor"
    )
)
_CAPACITY = re.compile(r"\d+(?:gb|tb|mb|w|mhz|ghz|mm|hz|ms|k|p)?|g?ddr\d\w?|am[45]")
_BEFORE_A_SIZE = frozenset({"lga", "socket", "bus", "ddr4", "ddr5", "pcie", "m", "upto", "x"})
_BUILD = re.compile(
    r"\b(?:bộ|build|cấu hình)\s*(?:số\s*)?(\d{1,2})\b(?!\s*(?:linh|sản|thanh|món|máy|triệu))", re.I
)
_BULLET = re.compile(r"\s*(?:[-*•+]|\d+[.)])\s+")
_PARTS = {
    "ram": r"ram|bộ nhớ trong|memory",
    "drive": r"ssd|hdd|ổ cứng|ổ|storage",
    "psu": r"nguồn|psu|power supply",
    "screen": r"màn hình|monitor",
    "cpu": r"cpu|vi xử lý|processor",
    "gpu": r"card|vga|gpu",
    "board": r"mainboard|main|bo mạch chủ|motherboard",
    "case": r"vỏ|case|thùng máy",
    "cooler": r"tản nhiệt|tản|cooler",
}
_PART = re.compile("|".join(rf"(?P<{kind}>\b(?:{words})\b)" for kind, words in _PARTS.items()), re.IGNORECASE)
# Numbers that only one kind of part has.
_ONLY_OF = {"cores": "cpu", "threads": "cpu", "hz": "screen", "inch": "screen", "nits": "screen"}
_PART_BEHIND = re.compile(rf"\s+(?:{_PART.pattern})", re.IGNORECASE)
_ANOTHER = re.compile(r"\W*(?:/|,|và|hoặc|hay|and|or)\W*", re.IGNORECASE)
# "RTX 5060 Ti 8GB (there is also a 16GB version)"
_OTHER_VERSION = re.compile(r"\b(?:có|còn)\s+(?:cả\s+)?(?:phiên )?bản\b|\balso\b", re.IGNORECASE)
_SENTENCE_END = re.compile(r"(?<=[.!?;])\s+(?=[^\d\s])")

_NOT = re.compile(
    r"\b(không|chưa|chẳng|no|not|cannot|can't|don't|doesn't|isn't|without|never)\b", re.IGNORECASE
)
# "faster than the 8GB version": about the other one.
_THAN = re.compile(r"\b(?:hơn|so với|than|versus|vs)\s+(?:\w+\s+){0,3}$", re.IGNORECASE)
# "VRAM (8GB so với 10GB)": one number for each product of the line.
_VERSUS_NEXT = re.compile(rf"\s*(?:so với|thay vì|than|versus|vs\.?)\s+{NUMBER}", re.IGNORECASE)
_LATER = re.compile(
    r"\b(khi|nếu|để|sẽ|once|if|when|until|will|to (?:add|save)|thẻ|nút|button|cards? (?:to|below|above))\b",
    re.IGNORECASE,
)
# Right in front of an amount: it is a difference, a limit, or the budget, not the price of something.
_DIFFERENCE = re.compile(
    r"(?:hơn|chênh(?: lệch)?|tiết kiệm|dư|thừa|còn lại|vượt|thêm|giảm|bớt|tăng|bù|difference|sav(?:e|es|ing)"
    r"|over|under|left|extra|cheaper|more|less)"
    r"(?:\s+(?:ngân sách|giá|tại cửa hàng|bộ|build|so với|được|khoảng"
    r"|mức|là|của|by|than|of|about|\d))*[\s:~]*$",
    re.IGNORECASE,
)
_AFTER_DIFFERENCE = re.compile(
    r"\s*(?:đ|vnđ|vnd)?\s*(?:less|more|cheaper|over|under|left|(?:đắt|rẻ|cao|thấp|nhiều|ít) hơn)\b",
    re.IGNORECASE,
)
_ADVICE = re.compile(
    r"\b(nếu|có thể|nên|muốn|cần|từ|tối thiểu|if|could|should|may|need|least)\b|\?", re.IGNORECASE
)
# General knowledge about hardware, not what the shop says of one product.
_USUALLY = re.compile(r"\b(thường|trở lên|usually|typically|at least|or more)\b", re.IGNORECASE)
_BUDGET = re.compile(r"(?:ngân sách|kinh phí|budget)[^.;,(\d]{0,30}$", re.IGNORECASE)
_PROPOSED = re.compile(r"tối thiểu|ít nhất|nâng|tăng|lên|thêm|minimum|least|raise|increase", re.IGNORECASE)
_LIMIT = re.compile(r"(?:dưới|không quá|tối đa|under|below|within(?: your)?|up to)[\s:~]*$", re.IGNORECASE)
_TOTAL = re.compile(r"(?:tổng|total)[^.;\d]{0,30}$", re.IGNORECASE)
_NEXT_PRICE = re.compile(r"[^.;\d]{0,60}$")
_BENCHMARK = re.compile(
    r"(?P<fps>\d+)\s*(?:-|\u2013|đến|tới)?\s*\d*\+?\s*(?:fps|khung hình)"
    r"|\d[\d.,]*\s*%[^.;\n]{0,25}(?:nhanh|mạnh|hiệu năng|hiệu suất chơi|faster|performance|better)"
    r"|(?:nhanh|mạnh|hiệu năng|faster|stronger)[^.;\n]{0,30}?\d[\d.,]*\s*(?:%|lần|times)"
    r"|(?:cinebench|3dmark|passmark|geekbench|time spy)[^.;\n]{0,30}\d{3,}"
    r"|\d[\d.,]{2,}\s*(?:điểm|points)\b",
    re.IGNORECASE,
)
_FITS = re.compile(
    r"hoàn toàn (?:tương thích|phù hợp với nhau)"
    r"|(?:đã )?(?:được )?xác nhận (?:là )?(?:hoàn toàn )?tương thích"
    r"|(?:đảm bảo|chắc chắn) tương thích|tương thích (?:hoàn toàn|100%|với nhau)|100% tương thích"
    r"|fully compatible|confirmed (?:to be )?compatible|confirmed to work",
    re.IGNORECASE,
)
_ADDED = re.compile(
    r"đã (?:được )?(?:thêm|bỏ|cho|đưa)[^.;\n]{0,80}(?:vào|trong) giỏ|added [^.;\n]{0,60}to (?:your|the) cart",
    re.I,
)
_SAVED = re.compile(r"đã (?:được )?lưu|(?:have|has been|is|are|been) saved", re.IGNORECASE)
_PROMOTION = re.compile(
    r"khuyến mãi|khuyến mại|đang giảm|giảm giá (?:\d|còn|tới|đến|sốc)|quà tặng|tặng kèm|tặng thêm|voucher"
    r"|freeship|miễn phí|on sale|discount|free shipping|free gift|promotion",
    re.IGNORECASE,
)
_WARRANTY = re.compile(r"bảo hành|warranty", re.IGNORECASE)
_STOCK_COUNT = re.compile(
    r"(?:còn|tồn kho|có sẵn|in stock)\D{0,12}(\d+)\s*(?:chiếc|cái|sản phẩm|con|units|pcs)", re.I
)
_AVAILABLE = re.compile(r"\b(?:còn hàng|sẵn hàng|có sẵn|in stock)\b", re.IGNORECASE)
_SOLD_OUT = re.compile(r"\b(?:hết hàng|tạm hết|out of stock|sold out)\b", re.IGNORECASE)

# Allowed, and only counted: a tool result cannot settle these.
_NOTED = {
    "superlative": re.compile(
        r"(?:rẻ|mạnh|tốt|nhanh|cao cấp) nhất|cheapest|strongest|fastest|\bbest\b", re.I
    ),
    "praise": re.compile(r"mạnh mẽ|mượt|xuất sắc|vượt trội|ấn tượng|powerful|smooth|excellent", re.I),
}
_PLATFORM = re.compile(r"\b(?:LGA\s?\d{4}|AM[45]|DDR[345])\b", re.IGNORECASE)


@dataclass(frozen=True)
class Problem:
    code: Code
    # The sentence in question: its line, and where in it. Then the words that have no evidence.
    line: int
    start: int
    end: int
    said: str


@dataclass(frozen=True)
class _Mention:
    """Words that name a product, and every product they may mean."""

    start: int
    end: int
    names: frozenset[str]


@dataclass
class _Line:
    number: int
    text: str
    mentions: list[_Mention]
    # What the line is about when it names nothing itself.
    about: frozenset[str]
    builds: list[re.Match[str]] = field(default_factory=list)
    # The build the lines above were about.
    build: int | None = None
    # In a table: what each column is about.
    columns: list[frozenset[str]] = field(default_factory=list)


@dataclass
class Result:
    problems: list[Problem] = field(default_factory=list)
    # Products a problem is about whose specifications were not read in this turn: worth a look first.
    unread: set[str] = field(default_factory=set)
    # What was said that this check does not judge, by kind.
    noted: Counter[str] = field(default_factory=Counter)


def check(answer: str, evidence: Evidence) -> Result:
    result = Result()
    words = {name: _words(name) for name in evidence.products}
    for line in _lines(answer, evidence, words):
        _check_amounts(line, evidence, result)
        _check_quantities(line, evidence, result)
        _check_stock(line, evidence, result)
        _check_claims(line, evidence, result)
        for kind, pattern in _NOTED.items():
            result.noted[kind] += len(pattern.findall(line.text))
        platforms = (match[0].casefold() for match in _PLATFORM.finditer(line.text))
        result.noted["platform"] += sum(platform not in evidence.text for platform in platforms)
    result.noted += Counter()  # drops the zeros
    return result


def without(answer: str, problems: Sequence[Problem]) -> str:
    """The answer without the sentences in question; "" when nothing worth reading is left."""
    lines = answer.split("\n")
    dropped: set[int] = set()
    # From the end, so that the places before stay right.
    for number, start, end in sorted({(p.line, p.start, p.end) for p in problems}, reverse=True):
        text = lines[number]
        rest = f"{text[:start]}{text[end:].lstrip() if start else text[end:]}".rstrip()
        # What is left of a bullet or a table row would say nothing, or something else.
        if "|" in text or not _WORD.search(_BULLET.sub("", rest)) or rest.count("**") % 2:
            dropped.add(number)
        else:
            lines[number] = rest
    for number in sorted(dropped):
        # The lines under a dropped one are about the same thing.
        depth = _indent(lines[number])
        below = number + 1
        while below < len(lines) and lines[below].strip() and _indent(lines[below]) > depth:
            dropped.add(below)
            below += 1
    kept = [line for number, line in enumerate(lines) if number not in dropped]
    while kept and (not kept[-1].strip() or (dropped and kept[-1].rstrip(" *").endswith(":"))):
        kept.pop()
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()


def _lines(answer: str, evidence: Evidence, words: dict[str, list[str]]) -> Iterator[_Line]:
    about: frozenset[str] = frozenset()
    named_at, named_in_bullet = 0, False
    columns: list[frozenset[str]] = []
    build: int | None = None
    for number, raw in enumerate(answer.split("\n")):
        # As long as before, so that places in it are places in the answer.
        text = raw.replace("*", " ")
        if not text.strip():
            continue
        mentions = _mentions(text, words)
        builds = list(_BUILD.finditer(text))
        if text.strip().startswith("|"):
            if not columns:
                columns = [
                    frozenset().union(*(m.names for m in mentions if start <= m.start < end))
                    for start, end in _cells(text)
                ]
            yield _Line(number, text, mentions, frozenset(), builds, None, columns)
            continue
        columns = []
        bullet = bool(_BULLET.match(raw))
        if mentions:
            about = frozenset().union(*(mention.names for mention in mentions))
            named_at, named_in_bullet = _indent(raw), bullet
        elif _indent(raw) < named_at or (_indent(raw) == named_at and (named_in_bullet or not bullet)):
            about = frozenset()
        yield _Line(number, text, mentions, about, builds, build)
        build = int(builds[-1][1]) if builds else build


def _cells(row: str) -> list[tuple[int, int]]:
    bars = [match.start() for match in re.finditer(r"\|", row)] + [len(row)]
    return list(pairwise(bars))


def _check_amounts(line: _Line, evidence: Evidence, result: Result) -> None:
    known = evidence.every_amount()
    named = _named(line)
    exact = exact_amounts(line.text)
    prices = []
    for amount, match in exact:
        before = line.text[: match.start()]
        if amount in evidence.asked and _BUDGET.search(before):
            continue  # also in "over your budget of 30.000.000đ"
        if _DIFFERENCE.search(before) or _AFTER_DIFFERENCE.match(line.text, match.end()):
            if not _may_differ_by(amount, match.start(), line, evidence):
                result.problems.append(_problem("price", line, match))
        elif amount not in known:
            result.problems.append(_problem("price", line, match))
            result.unread |= _unread(evidence, named)
        elif budget := _BUDGET.search(before) or _LIMIT.search(before):
            # The least a build costs, or a budget to raise it to, comes from the tools.
            proposed = not evidence.asked or _PROPOSED.search(budget[0])
            if amount not in (evidence.amounts if proposed else evidence.asked):
                result.problems.append(_problem("wrong_price", line, match))
        else:
            prices.append((amount, match))
    for amount, tolerance, match in rounded_amounts(line.text):
        # Without a product it is advice, such as raising the budget to 30 million.
        about = _DIFFERENCE.search(line.text[: match.start()]) or not line.mentions
        if not about and not any(abs(amount - other) < tolerance for other in known):
            result.problems.append(_problem("price", line, match))
            result.unread |= _unread(evidence, named)

    shared = evidence.amounts.union(*evidence.builds.values())
    for names, amount, match in _pairs(line, prices):
        own: set[int] = set().union(*(evidence.products[name].amounts for name in names))
        if own and amount not in own and amount not in shared:
            result.problems.append(_problem("wrong_price", line, match))
    for amount, match in prices:
        own = set().union(*(evidence.builds.get(version, set()) for version in _priced(line, match.start())))
        if own and amount not in own:
            result.problems.append(_problem("wrong_price", line, match))


def _may_differ_by(amount: int, position: int, line: _Line, evidence: Evidence) -> bool:
    """Whether two known amounts are this far apart, or the customer named it as a limit."""
    versions = {int(match[1]) for match in line.builds}
    of_parts = any(mention.start < position for mention in line.mentions)
    if versions and not of_parts and versions <= evidence.builds.keys():
        # Said of builds: from one of these to another, or to the budget.
        totals = evidence.amounts.union(*evidence.builds.values())
        stated = set().union(*(evidence.differences.get(version, set()) for version in versions))
        own = set().union(*(evidence.builds[version] for version in versions))
        return amount in stated or any(abs(total - other) == amount for total in own for other in totals)
    known = evidence.every_amount()
    if amount in set().union(*evidence.differences.values()):
        return True
    return (not versions and amount in evidence.amounts) or any(other - amount in known for other in known)


def _priced(line: _Line, position: int) -> set[int]:
    """The builds whose total may stand here, as in "bộ 2 có tổng giá 26.389.000đ"."""
    before = [match for match in line.builds if match.end() <= position]
    # "Bộ 2 rẻ hơn bộ 1 (26.389.000đ)" is the total of either.
    either = before[-2:] if before and _THAN.search(line.text[: before[-1].start()]) else before[-1:]
    start = before[-1].end() if before else 0
    between = line.text[start:position]
    if any(start <= mention.start < position for mention in line.mentions) or _PART.search(between):
        return set()
    if not before:
        is_total = re.fullmatch(r"\W*(?:tổng|total)[^.;\d]{0,30}", between, re.IGNORECASE)
        return {line.build} if is_total and line.build else set()
    if not _NEXT_PRICE.match(between) and not _TOTAL.search(between):
        return set()
    return {int(match[1]) for match in either}


def _pairs(
    line: _Line, prices: list[tuple[int, re.Match[str]]]
) -> Iterator[tuple[frozenset[str], int, re.Match[str]]]:
    """Which products each amount is written for, where that is clear."""
    if line.columns:
        for amount, match in prices:
            if names := _column(line, match.start()):
                yield names, amount, match
    elif len(line.mentions) == 1:
        for amount, match in prices:
            yield line.mentions[0].names, amount, match
    elif not line.mentions and len(prices) == 1 and line.about:
        yield line.about, *prices[0]
    else:
        for amount, match in prices:
            # "A 9.000.000đ, B (8.000.000đ)": right behind the name.
            before = [mention for mention in line.mentions if mention.end <= match.start()]
            if before and len(line.text[before[-1].end : match.start()].split()) <= MAX_WORDS_TO_PRICE:
                yield before[-1].names, amount, match


def _column(line: _Line, position: int) -> frozenset[str]:
    cells = zip(_cells(line.text), line.columns, strict=False)
    return next(
        (
            names
            for (start, end), names in cells
            if start <= position < end and not _OTHER_VERSION.search(line.text, start, position)
        ),
        frozenset(),
    )


def _check_quantities(line: _Line, evidence: Evidence, result: Result) -> None:
    for quantity, match in quantity_matches(line.text):
        if _is_known(quantity, evidence.quantities):
            continue
        if quantity.unit == "months":
            if _WARRANTY.search(line.text) and not any(
                _is_known(quantity, evidence.products[name].quantities)
                for name in (_named(line) or evidence.products)
            ):
                result.problems.append(_problem("stock", line, match))
                result.unread |= _unread(evidence, _named(line))
            continue
        start, end = _sentence(line.text, match.start())
        if quantity.unit == "w" and _USUALLY.search(line.text[start:end]):
            result.noted["general_number"] += 1
            continue
        if behind := _PART_BEHIND.match(line.text, match.end()):
            # "32GB RAM" next to the name of a card.
            names = _of_kind(behind.lastgroup, evidence)
        else:
            names = _owner(line, match.start(), quantity, evidence)
            if _VERSUS_NEXT.match(line.text, match.end()):
                names = _named(line)
            # The "Màn Hình" of "Card Màn Hình Arc A750 8GB" is part of the name, and no monitor.
            elif not names and not any(m.start <= match.start() < m.end for m in line.mentions):
                names = _unnamed_part(line, match.start(), evidence)
            only = _ONLY_OF.get(quantity.unit)
            if only and names and not {_kind(name) for name in names} & {only, None}:
                # "i9-14900KF and GT 1030. Its 24 cores ...": not the part named last.
                names = _of_kind(only, evidence)
        if not names:
            result.noted["general_number"] += 1
            continue
        if any(_is_known(quantity, evidence.products[name].quantities) for name in names):
            continue
        result.problems.append(_problem("spec", line, match))
        result.unread |= _unread(evidence, names)


def _owner(line: _Line, position: int, quantity: Quantity, evidence: Evidence) -> frozenset[str]:
    """The products a number is about. None when another kind of part stands between, as in
    "RTX 5070, RAM 32GB"."""
    if names := _column(line, position):
        return names
    before = [mention for mention in line.mentions if mention.end <= position]
    if any(mention.start <= position < mention.end for mention in line.mentions):
        return frozenset()
    if before:
        names, start = before[-1].names, before[-1].end
    elif line.mentions:
        # In front of the first name: "bản 8GB của RTX 5060 Ti", but as often about something else.
        return frozenset()
    else:
        names, start = line.about or _only_one(evidence), 0
    between = line.text[start:position]
    if _ANOTHER.fullmatch(between) or _OTHER_VERSION.search(between):
        return frozenset()  # "RTX 5060 Ti (8GB / 16GB)": both versions
    kinds = {kind for name in names if (kind := _kind(name))}
    if quantity.unit == "w" and "gpu" in kinds:
        # A card's data has its own power and the supply it needs.
        needs = [name for name in names if sum(q.unit == "w" for q in evidence.products[name].quantities) > 1]
        kinds |= {"psu"} if needs else set()
    others = [match for match in _PART.finditer(between) if match.lastgroup not in kinds]
    return frozenset() if others or _NOT.search(between) or _THAN.search(between) else names


def _only_one(evidence: Evidence) -> frozenset[str]:
    """The product, when this turn was about a single one."""
    names = [name for name, facts in evidence.products.items() if facts.amounts]
    return frozenset(names) if len(names) == 1 else frozenset()


def _unnamed_part(line: _Line, position: int, evidence: Evidence) -> frozenset[str]:
    """The parts that "RAM 32GB" may be about, when no product is named. None when it is advice."""
    parts = list(_PART.finditer(line.text, 0, position))
    start, _ = _sentence(line.text, position)
    if not parts:
        return frozenset()
    if len(line.text[parts[-1].end() : position].split()) > MAX_WORDS_TO_SIZE or _ADVICE.search(
        line.text[start:position]
    ):
        return frozenset()
    return _of_kind(parts[-1].lastgroup, evidence)


def _of_kind(kind: str | None, evidence: Evidence) -> frozenset[str]:
    return frozenset(
        name for name, facts in evidence.products.items() if facts.amounts and _kind(name) == kind
    )


def _check_stock(line: _Line, evidence: Evidence, result: Result) -> None:
    names = _named(line)
    facts = [evidence.products[name] for name in names]
    for match in _STOCK_COUNT.finditer(line.text):
        if facts and not any(int(match[1]) in fact.stocks for fact in facts):
            result.problems.append(_problem("stock", line, match))
            result.unread |= _unread(evidence, names)
    states = {fact.in_stock for fact in facts}
    for pattern, contrary in ((_AVAILABLE, {False}), (_SOLD_OUT, {True})):
        claim = pattern.search(line.text)
        if claim and states == contrary and not _NOT.search(line.text):
            result.problems.append(_problem("stock", line, claim))


def _check_claims(line: _Line, evidence: Evidence, result: Result) -> None:
    for match in _BENCHMARK.finditer(line.text):
        # A goal the customer set may be repeated, and what a tool says too.
        if match[0].casefold() not in evidence.text and f"{match['fps']}fps" not in evidence.text:
            result.problems.append(_problem("benchmark", line, match))

    fits = [evidence.fits[number] for number in _versions(line) if number in evidence.fits]
    fits = fits or list(evidence.fits.values())
    claim = _FITS.search(line.text)
    # Two parts that go together in a PC that is not complete: a check ran, and says so in its warnings.
    checked = any(fits) or (not fits and '"fit"' in evidence.text)
    if claim and not checked and not _denied(line, claim):
        result.problems.append(_problem("fit", line, claim))

    in_cart = "get_cart" in evidence.called and not evidence.cart_is_empty
    for pattern, shown in ((_ADDED, in_cart), (_SAVED, "get_saved_builds" in evidence.called)):
        claim = pattern.search(line.text)
        if claim and not shown and not _denied(line, claim, later=True):
            result.problems.append(_problem("done", line, claim))

    for match in _PROMOTION.finditer(line.text):
        if match[0].casefold() not in evidence.text and not _denied(line, match, later=True):
            result.problems.append(_problem("promotion", line, match))


def _versions(line: _Line) -> list[int]:
    return [int(match[1]) for match in line.builds] or ([line.build] if line.build else [])


def _denied(line: _Line, match: re.Match[str], *, later: bool = False) -> bool:
    start, end = _sentence(line.text, match.start())
    sentence = line.text[start:end]
    return bool(
        _NOT.search(sentence) or (later and _LATER.search(sentence)) or sentence.rstrip().endswith("?")
    )


def _mentions(text: str, words: dict[str, list[str]]) -> list[_Mention]:
    """The longest runs of words that a line shares with product names."""
    found = [(match[0].casefold(), match.start(), match.end()) for match in _WORD.finditer(text)]
    line = [word for word, _, _ in found]
    runs: dict[int, tuple[int, set[str]]] = {}
    for name, own in words.items():
        for at, start in (
            (a, s) for a, word in enumerate(line) for s, other in enumerate(own) if word == other
        ):
            if at and start and line[at - 1] == own[start - 1]:
                continue  # inside a longer run
            length = 1
            while at + length < len(line) and start + length < len(own):
                if line[at + length] != own[start + length]:
                    break
                length += 1
            if not _names_something(line[at : at + length]):
                continue
            best, names = runs.get(at, (0, set()))
            if length > best:
                runs[at] = (length, {name})
            elif length == best:
                names.add(name)
    mentions: list[_Mention] = []
    taken: set[int] = set()
    for at, (length, names) in sorted(runs.items(), key=lambda item: -item[1][0]):
        covered = range(at, at + length)
        if not taken.intersection(covered):
            taken.update(covered)
            mentions.append(_Mention(found[at][1], found[at + length - 1][2], frozenset(names)))
    return sorted(mentions, key=lambda mention: mention.start)


def _names_something(run: Sequence[str]) -> bool:
    telling = [word for word in run if word not in _COMMON]
    # A model number, such as "rtx 5060" or "b450m": three digits, and not a size or a speed.
    models = [
        word
        for word, before in zip(run, ["", *run], strict=False)
        if len(re.findall(r"\d", word)) >= 3
        and (not _CAPACITY.fullmatch(word) or (word.isdecimal() and before and before not in _BEFORE_A_SIZE))
    ]
    if models:
        return True
    return (
        len(run) >= MIN_WORDS and any(not _CAPACITY.fullmatch(word) for word in telling) and len(telling) >= 2
    )


def _words(name: str) -> list[str]:
    return [match[0].casefold() for match in _WORD.finditer(name)]


def _kind(name: str) -> str | None:
    match = _PART.search(name)
    return match.lastgroup if match else ("gpu" if re.search(r"\b(rtx|gtx|rx|arc)\b", name, re.I) else None)


def _named(line: _Line) -> frozenset[str]:
    return frozenset().union(*(mention.names for mention in line.mentions)) if line.mentions else line.about


def _unread(evidence: Evidence, names: frozenset[str]) -> set[str]:
    return {name for name in names if not evidence.products[name].complete}


def _is_known(quantity: Quantity, known: set[Quantity]) -> bool:
    # A terabyte is 1000GB on one product page and 1024GB on the next; clocks and sizes are rounded.
    margin = {"gb": 0.025, "mhz": 0.012, "mm": 0.01, "inch": 0.02}.get(quantity.unit, 0)
    return any(
        other.unit == quantity.unit and abs(other.value - quantity.value) <= margin * other.value
        for other in known
    )


def _problem(code: Code, line: _Line, match: re.Match[str]) -> Problem:
    return Problem(code, line.number, *_sentence(line.text, match.start()), match[0].strip())


def _sentence(text: str, position: int) -> tuple[int, int]:
    start = 0
    for end in _SENTENCE_END.finditer(text):
        if end.start() > position:
            return start, end.start()
        start = end.end()
    return start, len(text)


def _indent(text: str) -> int:
    return len(text) - len(text.lstrip())
