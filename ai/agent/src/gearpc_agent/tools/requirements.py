"""The one tool the agent runs itself: it changes what is remembered about the customer, not the shop."""

import re
import unicodedata
from collections.abc import Iterable
from typing import Any

from gearpc_agent.context.requirements import RequirementsPatch
from gearpc_agent.tools.gateway import ToolDefinition

NEEDS = ("add_main_needs", "add_secondary_needs")
NO_USE_NAMED = (
    "No use was recorded: the customer has not said what the PC is for. Do not guess. Ask them, and do not"
    " build anything yet."
)
# Words that say nothing about a use, in Vietnamese without accents and in English.
_NO_USE = """
    a about ah alo anh around ban bo budget build buy cai can cau chao chi chiec cho co computer con cu
    cua cung da di dong duoc duoi em for gia giup ha hello help hey hi i khoang la lap loi maximum may
    me million minh mot mua muon my need ngan nha nhe nhu o oi ok pc please rap roi sach shop tam the
    thi thoi tien tinh toi tong tr trieu tu tui u under van vay vnd voi want with xin
"""
_SAYS_NO_USE = frozenset(_NO_USE.split())
ONE_PART_WANTED = (
    "Nothing was built: the customer asked for one kind of part, not for a PC. Find it with search_products,"
    " with the amount they gave as max_price."
)
_PART = "card vga gpu cpu chip ram ssd hdd mainboard main psu nguon case cooler"
_PARTS = frozenset(_PART.split())
# "bộ", "máy", "ráp", "cấu hình", "dàn". Some mean other things too; the LLM then decides. Not "lắp": without
# accents it is also the "lập" of "lập trình".
_PC = "pc pcs build computer rig setup bo may rap cau dan"
_WHOLE_PC = frozenset(_PC.split())


def asks_only_for_a_part(messages: Iterable[str]) -> bool:
    """Whether the customer named a kind of part and never a whole PC: "card train AI 20 triệu"."""
    words = set().union(*(_words(message) for message in messages))
    return bool(words & _PARTS) and not words & _WHOLE_PC


def names_no_use(messages: Iterable[str]) -> bool:
    """Whether the customer surely never said what the PC is for: "build me a PC", "25 triệu". One word that
    is not known here is enough to leave the judgement to the LLM."""
    return all(_words(message) <= _SAYS_NO_USE for message in messages)


def _words(text: str) -> set[str]:
    plain = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return set(re.findall(r"[a-z]+", "".join(char for char in plain if not unicodedata.combining(char))))


def _plain(schema: Any, definitions: dict[str, Any]) -> Any:
    """Without what Gemini does not know: references, which it does not follow, and additionalProperties,
    which logs a warning on every call. `apply` refuses unknown fields anyway."""
    if isinstance(schema, dict):
        if "$ref" in schema:
            return _plain(definitions[schema["$ref"].rpartition("/")[2]], definitions)
        hidden = ("$defs", "additionalProperties")
        return {key: _plain(value, definitions) for key, value in schema.items() if key not in hidden}
    if isinstance(schema, list):
        return [_plain(item, definitions) for item in schema]
    return schema


_schema = RequirementsPatch.model_json_schema()

UPDATE_REQUIREMENTS = ToolDefinition(
    name="update_requirements",
    description=(
        "Remember what the customer wants for the rest of the conversation. Call it whenever the customer"
        " states, changes or drops a budget, a use, a brand, a part they own or another firm condition, or"
        " decides to take a product. Send only what changed; everything else stays as it is. Record only what"
        " the customer said in words, never your own suggestions or guesses. Searching for or asking about"
        " something is not a requirement by itself. It can run together with a search or build_pc,"
        " and is done first."
    ),
    parameters=_plain(_schema, _schema.get("$defs", {})),
)
