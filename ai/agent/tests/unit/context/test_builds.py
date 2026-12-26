from fakes import built, listed, part

from gearpc_agent.context.builds import BuildCard, activate, describe_build, for_model
from gearpc_agent.context.products import ProductBook
from gearpc_agent.context.prompt import build_prompt

BEST = built()
CHEAPER = built(
    2,
    kind="cheaper",
    total_price=13_500_000,
    parts=[BEST["parts"][0], part("gpu", "RTX 3070 8GB", 9_500_000)],
)


def cards(*builds: dict[str, object]) -> list[BuildCard]:
    return [BuildCard.model_validate(build) for build in builds]


def test_alternatives_are_shown_by_how_they_differ() -> None:
    known = ProductBook().with_codes({"products": [listed("something else")]})[0]
    _, shown = for_model({"builds": [], "minimum_budget": None}, cards(BEST, CHEAPER), known)
    best, cheaper = shown["builds"]
    assert [(p["code"], p["name"]) for p in best["parts"]] == [
        ("p2", "Ryzen 5 5600X"),
        ("p3", "RTX 3080 10GB"),
    ]
    assert cheaper["price_compared"] == "2.500.000đ less than version 1"
    assert [(p["code"], p["name"]) for p in cheaper["parts_unlike_version_1"]] == [("p4", "RTX 3070 8GB")]
    assert "id" not in str(shown).replace("Ryzen", "")


def test_the_llm_never_sees_the_codes_of_the_verdict() -> None:
    [sure], [unsure] = (
        for_model(
            {},
            cards(built(verdict=verdict, checks=["WARNING: BIOS", "UNKNOWN: Size of the case"])),
            ProductBook(),
        )[1]["builds"]
        for verdict in ("verified", "needs_check")
    )
    assert "are confirmed" in sure["fit"] and "Size of the case" not in sure["fit"]
    assert "NOT fully confirmed" in unsure["fit"] and unsure["fit"].endswith("Size of the case")
    assert "verified" not in str(sure) and "needs_check" not in str(unsure)


def test_what_changed_since_is_said() -> None:
    parts = [part("cpu", "Ryzen 5 5600X", 4_000_000, available=False)]
    dearer, gone = built(current_total_price=17_000_000), built(current_total_price=None, parts=parts)
    [first], [second] = (for_model({}, cards(b), ProductBook())[1]["builds"] for b in (dearer, gone))
    assert (first["total_price"], first["total_price_today"]) == ("16.000.000đ", "17.000.000đ")
    assert second["total_price_today"] == "a part is no longer sold"
    assert second["cannot_be_bought_now"] == ["Ryzen 5 5600X"]


def test_the_build_under_discussion_is_in_the_prompt_without_prices() -> None:
    owned = part("case", "My old case", 0, product_id=None, owned=True)
    [card] = cards(built(4, parts=[*BEST["parts"], owned]))
    prompt = build_prompt("rules", [], "now", None, activate(card))
    assert (
        "Version 4:\ncpu: p1 = Ryzen 5 5600X\ngpu: p2 = RTX 3080 10GB\ncase: owned = My old case"
        in prompt.known
    )
    assert "000000" not in prompt.known
    assert str(prompt.products.id_of("p2")) == BEST["parts"][1]["product_id"]
    assert describe_build(activate(card), prompt.products) in prompt.known


def test_what_is_left_of_the_budget_is_worked_out() -> None:
    screen = listed("Screen 27 inch", price_from=3_000_000)
    data = {"accessories": [screen]}
    amounts = []
    for budget in (30_000_000, 18_000_000):
        _, shown = for_model(data, cards(BEST), ProductBook(), budget=budget, new_accessories=False)
        [build] = shown["builds"]
        amounts.append((build["total_with_accessories"], build["budget_left"], build["over_budget_by"]))
        assert "your_answer_must_say" not in shown
    assert amounts == [("19.000.000đ", "11.000.000đ", None), ("19.000.000đ", None, "1.000.000đ")]
