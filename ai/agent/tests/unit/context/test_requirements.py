from typing import Any

import pytest
from fakes import listed

from gearpc_agent.context.products import ProductBook
from gearpc_agent.context.prompt import build_prompt
from gearpc_agent.context.requirements import (
    MAX_ENTRIES,
    InvalidPatchError,
    OwnedPart,
    Requirements,
    apply,
    describe,
)
from gearpc_agent.context.window import CompletedTurn
from gearpc_agent.limits import DEFAULT_LIMITS
from gearpc_agent.tools.requirements import UPDATE_REQUIREMENTS

GPU = listed("RTX 5060")
BOOK = ProductBook().with_codes({"products": [GPU, listed("RTX 3050")]})[0]


def changed(before: Requirements | None = None, **arguments: Any) -> Requirements:
    return apply(before or Requirements(), arguments, BOOK)


@pytest.fixture
def full() -> Requirements:
    return changed(
        budget=20_000_000,
        budget_for="whole PC",
        add_main_needs=["gaming_esports"],
        add_brands=["CPU: AMD"],
        choose_parts=["p1"],
    )


def test_state_02_only_the_budget_changes(full: Requirements) -> None:
    after = changed(full, budget=18_000_000)
    assert after == full.model_copy(update={"budget": 18_000_000})
    assert [(str(part.id), part.name) for part in after.parts] == [(GPU["id"], "RTX 5060")]


def test_state_03_nothing_disappears_unless_removed(full: Requirements) -> None:
    # Models fill in fields nobody spoke about.
    nulls = dict.fromkeys(["budget", "budget_for", "add_brands", "choose_parts", "remove"])
    assert changed(full, **nulls) == full
    assert changed(full, add_brands=[], remove=[]) == full
    assert changed(full, add_brands=["GPU: MSI"]).brands == ["CPU: AMD", "GPU: MSI"]

    after = changed(full, remove=["cpu: amd"])
    assert after == full.model_copy(update={"brands": []})


def test_replacing_an_entry_and_a_part(full: Requirements) -> None:
    after = changed(full, remove=["CPU: AMD", "p1", "budget"], add_brands=["CPU: Intel"], choose_parts=["p2"])
    assert (after.budget, after.budget_for, after.brands) == (None, None, ["CPU: Intel"])
    assert [part.name for part in after.parts] == ["RTX 3050"]


def test_repeating_something_changes_nothing(full: Requirements) -> None:
    assert changed(full, add_brands=["cpu: amd"], choose_parts=["p1"]) == full


@pytest.mark.parametrize(
    ("arguments", "hint"),
    [
        ({"budget": 20}, "budget"),
        ({"budget": 15_000_000, "choose_parts": ["p9"]}, "p9"),
        ({"budget": 15_000_000, "remove": ["GPU: Asus"]}, "CPU: AMD"),
        ({"brand": "AMD"}, "brand"),
        ({"add_other": [str(no) for no in range(MAX_ENTRIES + 1)]}, "add_other"),
        ({"add_brands": [str(no) for no in range(MAX_ENTRIES)]}, "remove some"),
        ({"add_main_needs": ["mining"]}, "add_main_needs"),
        ({"own_other_parts": [{"part_type": "gpu"}]}, "name"),
    ],
)
def test_refused_patch_changes_nothing_and_says_why(
    full: Requirements, arguments: dict[str, Any], hint: str
) -> None:
    before = full.model_copy(deep=True)
    with pytest.raises(InvalidPatchError, match="Nothing was recorded") as refused:
        changed(full, **arguments)
    assert hint in str(refused.value)
    assert full == before


def test_description(full: Requirements) -> None:
    assert describe(Requirements(), BOOK) == ""
    assert describe(full, BOOK).splitlines() == [
        "Budget: at most 20000000 VND for whole PC",
        "Main needs: gaming_esports",
        "Brands: CPU: AMD",
        "Chosen parts, prices to be looked up again: p1 = RTX 5060",
    ]


def test_ctx_06_requirements_stay_when_history_does_not_fit(full: Requirements) -> None:
    turns = [CompletedTurn(1, "x" * DEFAULT_LIMITS.max_history_tokens * 4, "ok")]
    prompt = build_prompt("rules", turns, "now", full)
    assert prompt.history_turns == 0
    assert "at most 20000000 VND" in prompt.system
    assert str(prompt.products.id_of("p1")) == GPU["id"]


def test_chosen_part_is_listed_once_when_also_named_in_an_earlier_turn(full: Requirements) -> None:
    turn = CompletedTurn(1, "hi", "RTX 3050, RTX 5060", list(BOOK.cards.values())[::-1])
    system = build_prompt("rules", [turn], "now", full).system
    assert system.count("RTX 5060") == 1
    assert "p2 = RTX 3050" in system
    assert "named, in this order: p2, p1" in system


def test_tool_schema_has_no_references() -> None:
    # Gemini's function declarations do not follow them.
    assert "$ref" not in str(UPDATE_REQUIREMENTS.parameters)


def test_a_need_is_either_main_or_secondary() -> None:
    before = changed(add_main_needs=["gaming_aaa", "ai"])
    after = changed(before, add_secondary_needs=["ai"])
    assert (after.main_needs, after.secondary_needs) == (["gaming_aaa"], ["ai"])
    assert changed(after, remove=["ai"]).secondary_needs == []


def test_owned_parts(full: Requirements) -> None:
    old = {"part_type": "gpu", "name": "GTX 1070", "vram_gb": 8}
    after = changed(full, own_products=["p2"], own_other_parts=[old])
    assert "Already owns: p2 = RTX 3050; GTX 1070 (gpu, gpu_chip GTX 1070, vram_gb 8)" in describe(
        after, BOOK
    )
    # Said again with more detail: corrected, not repeated.
    after = changed(after, own_other_parts=[{**old, "length_mm": 267}])
    assert [part.length_mm for part in after.owned_elsewhere] == [267]
    after = changed(after, remove=["gtx 1070", "p2"])
    assert (after.owned, after.owned_elsewhere) == ([], [])


def test_uses_recorded_before_the_codes_are_still_read() -> None:
    older = Requirements.model_validate(
        {"budget": 20_000_000, "purposes": ["gaming: Valorant"], "other": ["x"]}
    )
    assert (older.budget, older.other) == (20_000_000, ["x", "use: gaming: Valorant"])


@pytest.mark.parametrize(
    ("name", "chip"),
    [
        ("RTX 3060 12GB", "RTX 3060"),
        ("card rtx3060ti cũ", "RTX 3060 TI"),
        ("RTX 4070 Ti Super", "RTX 4070 TI SUPER"),
        ("Intel Arc A750", "ARC A750"),
        ("old card", None),
    ],
)
def test_the_chip_of_an_owned_card_is_read_from_its_name(name: str, chip: str | None) -> None:
    assert OwnedPart(part_type="gpu", name=name).gpu_chip == chip


def test_accessories_are_added_and_removed_by_name() -> None:
    wanted = apply(Requirements(), {"add_accessories": ["monitor", "mouse"]}, ProductBook())
    wanted = apply(wanted, {"add_accessories": ["mouse"], "budget": 30_000_000}, ProductBook())
    assert "The budget also pays for: monitor; mouse" in describe(wanted, ProductBook())
    assert apply(wanted, {"remove": ["monitor"]}, ProductBook()).accessories == ["mouse"]
