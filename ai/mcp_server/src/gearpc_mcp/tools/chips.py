"""Who makes the chip of a graphics card. The shop files a card under who built it
around the chip: of its cards with an AMD chip, only a quarter have the brand AMD."""

import re
from typing import Literal

ChipMaker = Literal["AMD", "NVIDIA", "INTEL"]
_CALLED: dict[str, ChipMaker] = {
    "amd": "AMD",
    "radeon": "AMD",
    "amd radeon": "AMD",
    "nvidia": "NVIDIA",
    "geforce": "NVIDIA",
    "nvidia geforce": "NVIDIA",
    "intel": "INTEL",
    "intel arc": "INTEL",
    "arc": "INTEL",
}
# How the names of the cards show it. The rest are NVIDIA's, some with a bare code as the name.
_AMD = re.compile(r"\bradeon\b|\brx ?\d{3,4}", re.IGNORECASE)
_INTEL = re.compile(r"\barc\b", re.IGNORECASE)
_CARD_IN_QUERY = re.compile(r"\b(radeon|geforce|rx|rtx|gtx|arc)\b|\b(rx|rtx|gtx)\d", re.IGNORECASE)


def chip_maker(brand: str) -> ChipMaker | None:
    return _CALLED.get(" ".join(brand.casefold().split()))


def names_a_card(query: str) -> bool:
    return bool(_CARD_IN_QUERY.search(query))


def maker_of(card_name: str) -> ChipMaker:
    if _AMD.search(card_name):
        return "AMD"
    return "INTEL" if _INTEL.search(card_name) else "NVIDIA"
