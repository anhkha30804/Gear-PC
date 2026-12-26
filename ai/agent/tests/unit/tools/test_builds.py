from typing import Any

import pytest
from fakes import built, listed

from gearpc_agent.context.builds import BuildCard, activate
from gearpc_agent.context.requirements import Requirements
from gearpc_agent.tools.builds import MissingInformationError, fill_in, for_model, is_ready_to_build, not_used
from gearpc_agent.tools.gateway import ToolDefinition

ACTIVE = activate(BuildCard.model_validate(built(version=3)))
CHOSEN, OWNED = (
    {"id": product["id"], "name": product["name"]} for product in (listed("RTX 5060"), listed("Old case"))
)


def wants(**fields: Any) -> Requirements:
    return Requirements.model_validate({"budget": 30_000_000, "main_needs": ["gaming_aaa"], **fields})


def test_the_build_follows_what_was_recorded_and_not_the_model() -> None:
    requirements = wants(
        secondary_needs=["ai"],
        ai_work="heavy",
        resolution="1440p",
        min_ram_gb=32,
        brands=["CPU: AMD", "no Asus"],
        other=["white case"],
        parts=[CHOSEN],
        owned=[OWNED],
        owned_elsewhere=[{"part_type": "psu", "name": "Old PSU", "wattage": 650}],
    )
    filled = fill_in("build_pc", {"budget": 1, "main_needs": ["office"]}, requirements, None, "turn")
    del filled["idempotency_key"]
    assert filled == {
        "budget": 30_000_000,
        "main_needs": ["gaming_aaa"],
        "secondary_needs": ["ai"],
        "resolution": "1440p",
        "heavy_ai": True,
        "accessories": [],
        "min_ram_gb": 32,
        "min_ssd_gb": None,
        "chosen_product_ids": [CHOSEN["id"]],
        "owned_product_ids": [OWNED["id"]],
        "owned_parts": [{"part_type": "psu", "name": "Old PSU", "wattage": 650}],
        "brands": {"cpu": "AMD"},
    }
    assert not_used(requirements) == ["no Asus", "white case"]


def test_occasional_uses_alone_still_make_a_pc() -> None:
    filled = fill_in("build_pc", {}, wants(main_needs=[], secondary_needs=["office"]), None, "turn")
    assert (filled["main_needs"], filled["secondary_needs"]) == (["office"], [])


@pytest.mark.parametrize(
    ("fields", "missing"), [({"budget": None}, "budget"), ({"main_needs": []}, "PC is for")]
)
def test_nothing_is_built_on_a_guess(fields: dict[str, Any], missing: str) -> None:
    with pytest.raises(MissingInformationError, match=missing):
        fill_in("build_pc", {}, wants(**fields), None, "turn")


def test_the_version_under_discussion_is_the_default() -> None:
    changed = fill_in("change_build", {"remove": ["gpu"]}, wants(), ACTIVE, "turn")
    assert (changed["build_id"], changed["version"]) == (str(ACTIVE.build_id), 3)
    assert fill_in("change_build", {"version": 1}, wants(), ACTIVE, "turn")["version"] == 1
    assert fill_in("build_pc", {}, wants(), ACTIVE, "turn")["version"] == 3
    with pytest.raises(MissingInformationError, match="no build"):
        fill_in("get_builds", {}, wants(), None, "turn")


def test_persist_02_only_the_same_work_in_the_same_turn_shares_a_key() -> None:
    def key(turn: str = "turn", **arguments: Any) -> str:
        return str(fill_in("change_build", arguments, wants(), ACTIVE, turn)["idempotency_key"])

    assert key(remove=["gpu"]) == key(remove=["gpu"])
    assert len({key(remove=["gpu"]), key(remove=["ssd"]), key("next turn", remove=["gpu"])}) == 3


def test_the_model_does_not_see_what_the_code_fills_in() -> None:
    schema = {
        "type": "object",
        "properties": {"idempotency_key": {}, "build_id": {}, "version": {}},
        "required": ["idempotency_key", "build_id"],
        "$defs": {"OwnedPart": {}},
    }
    seen = for_model(ToolDefinition("change_build", "", schema)).parameters
    assert seen == {"type": "object", "properties": {"version": {}}, "required": []}
    assert for_model(ToolDefinition("build_pc", "", schema)).parameters["properties"] == {}
    assert for_model(ToolDefinition("search_products", "", schema)).parameters == schema


@pytest.mark.parametrize(
    ("wishes", "ready"),
    [
        ({"budget": 20_000_000, "main_needs": ["coding"]}, True),
        ({"budget": 20_000_000, "main_needs": ["coding"], "budget_for": "whole PC"}, True),
        ({"budget": 20_000_000}, False),
        ({"budget": 20_000_000, "main_needs": ["ai"], "budget_for": "graphics card"}, False),
        # The customer is asked first.
        ({"budget": 45_000_000, "main_needs": ["gaming_aaa"]}, False),
        ({"budget": 45_000_000, "main_needs": ["gaming_aaa"], "resolution": "1440p"}, True),
        ({"budget": 45_000_000, "main_needs": ["ai"]}, False),
        ({"budget": 45_000_000, "main_needs": ["ai"], "ai_work": "light"}, True),
    ],
)
def test_the_code_builds_only_when_nothing_is_left_to_ask(wishes: dict[str, Any], ready: bool) -> None:
    after = Requirements.model_validate(wishes)
    assert is_ready_to_build(Requirements(), after, None) is ready
    assert not is_ready_to_build(after, after.model_copy(update={"other": ["quiet"]}), ACTIVE)
