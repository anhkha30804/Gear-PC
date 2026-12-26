"""What the agent adds to the build tools: the LLM never fills in what the code already knows."""

import json
import re
from collections.abc import Sequence
from dataclasses import replace
from typing import Any, get_args
from uuid import NAMESPACE_OID, uuid5

from gearpc_agent.context.builds import ActiveBuild
from gearpc_agent.context.requirements import PartType, Requirements
from gearpc_agent.tools.gateway import ToolDefinition

BUILD_PC = "build_pc"
CHANGE_BUILD = "change_build"
CHOOSE_BUILD = "choose_build"
GET_BUILDS = "get_builds"
GET_SAVED_BUILDS = "get_saved_builds"
# These make another version the one under discussion.
ACTIVATING = frozenset({BUILD_PC, CHANGE_BUILD, CHOOSE_BUILD, GET_SAVED_BUILDS})
WRITING = frozenset({BUILD_PC, CHANGE_BUILD})
ABOUT_A_BUILD = ACTIVATING | {GET_BUILDS}

# None: every argument of the tool.
_FILLED_IN: dict[str, frozenset[str] | None] = {
    BUILD_PC: None,
    CHANGE_BUILD: frozenset({"idempotency_key", "build_id"}),
    CHOOSE_BUILD: frozenset({"build_id"}),
    GET_BUILDS: frozenset({"build_id"}),
}
# The builder can hold these to a brand; anything else stays with the LLM to respect or mention.
_BRAND = re.compile(rf"\s*({'|'.join(set(get_args(PartType)) - {'hdd'})})\s*:\s*(.+?)\s*", re.IGNORECASE)
_WHOLE_PC = re.compile(r"\b(pc|computer|máy|bộ|build)\b", re.IGNORECASE)
SCREEN_MATTERS_ABOVE = 35_000_000
NO_BUILD_YET = "There is no build in this conversation yet. Use build_pc to make one."


class MissingInformationError(Exception):
    """The message is for the LLM: it says what to find out first."""


def for_model(tool: ToolDefinition) -> ToolDefinition:
    """The tool without the arguments that `fill_in` adds."""
    if tool.name not in _FILLED_IN:
        return tool
    hidden = _FILLED_IN[tool.name]
    schema = tool.parameters
    properties = {
        name: value
        for name, value in schema.get("properties", {}).items()
        if hidden is not None and name not in hidden
    }
    required = [name for name in schema.get("required", []) if name in properties]
    return replace(tool, parameters={"type": "object", "properties": properties, "required": required})


def fill_in(
    name: str,
    arguments: dict[str, Any],
    requirements: Requirements,
    active: ActiveBuild | None,
    turn_id: str,
) -> dict[str, Any]:
    """The full arguments of a build tool; those of other tools as they are."""
    if name not in _FILLED_IN:
        return arguments
    if name == BUILD_PC:
        filled = _wishes(requirements)
        if active:
            filled |= {"build_id": str(active.build_id), "version": active.version}
    elif active is None:
        raise MissingInformationError(NO_BUILD_YET)
    else:
        filled = {**arguments, "build_id": str(active.build_id)}
        if name == CHANGE_BUILD and filled.get("version") is None:
            filled["version"] = active.version
    if name in WRITING:
        # The same work asked again in the same turn, also after a crash, finds what was saved the first time.
        content = json.dumps(filled, sort_keys=True, ensure_ascii=False)
        filled["idempotency_key"] = str(uuid5(NAMESPACE_OID, f"{turn_id} {name} {content}"))
    return filled


def not_used(requirements: Requirements) -> list[str]:
    """Recorded conditions that the builder knows nothing about."""
    return [*(brand for brand in requirements.brands if not _BRAND.fullmatch(brand)), *requirements.other]


def is_outdated_by(before: Requirements, after: Requirements) -> bool:
    """Whether a build made before should be made again. Chosen parts do not count: they are recorded together
    with the change they belong to."""

    def relevant(requirements: Requirements) -> dict[str, Any]:
        return requirements.model_dump(exclude={"parts", "other", "budget_for"})

    return relevant(before) != relevant(after)


def is_ready_to_build(before: Requirements, after: Requirements, active: ActiveBuild | None) -> bool:
    """Whether what the customer just said leaves nothing to decide or ask: the next step is build_pc. False
    when in doubt, and the LLM decides."""
    if not after.budget or not after.main_needs or not is_outdated_by(before, after):
        return False
    if active:
        return True
    if after.budget_for and not _WHOLE_PC.search(after.budget_for):
        return False
    # The questions that come first because their answer changes the PC a lot.
    heavy_games = "gaming_aaa" in after.main_needs and after.budget > SCREEN_MATTERS_ABOVE
    heavy_games = "gaming_aaa" in after.main_needs and after.budget > SCREEN_MATTERS_ABOVE
    ask_screen = heavy_games and not after.resolution
    return not ask_screen and not ("ai" in after.main_needs and not after.ai_work)


def _wishes(requirements: Requirements) -> dict[str, Any]:
    missing = [
        what
        for what, known in (
            ("the budget", requirements.budget),
            ("what the PC is for", requirements.main_needs or requirements.secondary_needs),
        )
        if not known
    ]
    if missing:
        raise MissingInformationError(
            f"Not known yet: {' and '.join(missing)}. If the customer said it, record it with"
            " update_requirements and call build_pc again; otherwise ask."
        )
    brands = [match for brand in requirements.brands if (match := _BRAND.fullmatch(brand))]
    return {
        "budget": requirements.budget,
        # Someone who only named occasional uses still wants a PC for them.
        "main_needs": requirements.main_needs or requirements.secondary_needs,
        "secondary_needs": requirements.secondary_needs if requirements.main_needs else [],
        "resolution": requirements.resolution,
        "heavy_ai": requirements.ai_work == "heavy",
        "min_ram_gb": requirements.min_ram_gb,
        "min_ssd_gb": requirements.min_ssd_gb,
        "chosen_product_ids": _ids(requirements.parts),
        "owned_product_ids": _ids(requirements.owned),
        "owned_parts": [part.model_dump(exclude_none=True) for part in requirements.owned_elsewhere],
        "accessories": requirements.accessories,
        "brands": {match[1].lower(): match[2] for match in brands},
    }


def _ids(parts: Sequence[Any]) -> list[str]:
    return [str(part.id) for part in parts]
