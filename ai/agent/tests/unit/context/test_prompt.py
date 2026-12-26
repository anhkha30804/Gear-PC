import pytest
from fakes import listed

from gearpc_agent.context.products import ProductCard
from gearpc_agent.context.prompt import (
    Message,
    PromptTooLargeError,
    build_prompt,
)
from gearpc_agent.context.tokens import BYTES_PER_TOKEN, estimate_tokens
from gearpc_agent.context.window import CompletedTurn
from gearpc_agent.limits import DEFAULT_LIMITS, Limits


def turns_before(turn_no: int, text: str = "") -> list[CompletedTurn]:
    return [CompletedTurn(no, f"user-{no}{text}", f"ai-{no}{text}") for no in range(1, turn_no)]


def text_of(tokens: int) -> str:
    return "a" * (tokens * BYTES_PER_TOKEN)


def test_ctx_01_first_turn_has_only_the_current_message() -> None:
    prompt = build_prompt("rules", [], "hello")
    assert prompt.system == "rules"
    assert prompt.messages == [Message("user", "hello")]
    assert prompt.history_turns == 0


@pytest.mark.parametrize(
    ("current", "first", "last"),
    [
        pytest.param(2, 1, 1, id="turn 2"),
        pytest.param(10, 1, 9, id="ctx_02: turn 10 sees 1-9"),
        pytest.param(11, 2, 10, id="ctx_03: turn 11 no longer sees 1"),
        pytest.param(16, 7, 15, id="turn 16"),
        pytest.param(100, 91, 99, id="turn 100"),
    ],
)
def test_ctx_02_03_window(current: int, first: int, last: int) -> None:
    prompt = build_prompt("rules", turns_before(current), "now")

    expected = []
    for no in range(first, last + 1):
        expected += [Message("user", f"user-{no}"), Message("assistant", f"ai-{no}")]
    assert prompt.messages == [*expected, Message("user", "now")]
    assert prompt.history_turns == last - first + 1


def test_ctx_06_long_history_drops_the_oldest_turns_first() -> None:
    # Two texts per turn: each turn takes a bit over 2/5 of the history budget, so two fit and three do not.
    prompt = build_prompt("rules", turns_before(10, text_of(DEFAULT_LIMITS.max_history_tokens // 5)), "now")
    assert [message.content.split("a" * 9)[0] for message in prompt.messages] == [
        "user-8",
        "ai-8",
        "user-9",
        "ai-9",
        "now",
    ]


def test_ctx_06_an_oversized_turn_is_not_skipped_over() -> None:
    turns = turns_before(4)
    turns[1] = CompletedTurn(2, text_of(DEFAULT_LIMITS.max_history_tokens), "ok")
    prompt = build_prompt("rules", turns, "now")
    assert [message.content for message in prompt.messages] == ["user-3", "ai-3", "now"]


def test_ctx_06_a_long_message_leaves_less_room_for_history() -> None:
    message = text_of(DEFAULT_LIMITS.max_input_tokens - 100)
    prompt = build_prompt("rules", turns_before(10, text_of(20)), message)
    assert 0 < prompt.history_turns < 9
    assert prompt.messages[-1].content == message
    assert prompt.estimated_tokens <= DEFAULT_LIMITS.max_input_tokens


def test_ctx_06_a_message_that_can_never_fit_is_refused() -> None:
    with pytest.raises(PromptTooLargeError):
        build_prompt("rules", [], text_of(DEFAULT_LIMITS.max_input_tokens))


def test_estimated_tokens_cover_everything_sent() -> None:
    prompt = build_prompt("rules", turns_before(5), "now")
    parts = [prompt.system, *(message.content for message in prompt.messages)]
    assert prompt.estimated_tokens == sum(estimate_tokens(part) for part in parts)


def test_vietnamese_counts_more_than_its_plain_spelling() -> None:
    assert estimate_tokens("Giảm xuống 18 triệu nhưng giữ nguyên GPU") > estimate_tokens(
        "Giam xuong 18 trieu nhung giu nguyen GPU"
    )


def test_products_of_earlier_turns_are_listed_only_for_turns_in_the_prompt() -> None:
    turns = turns_before(12)
    for turn in (turns[0], turns[-1]):
        turn.products.append(ProductCard.model_validate(listed(f"Card {turn.turn_no}")))
    prompt = build_prompt("rules", turns, "now")
    assert prompt.system.startswith("rules\n\n")
    assert "p1 = Card 11" in prompt.system
    assert "Card 1\n" not in prompt.system
    assert build_prompt("rules", turns_before(3), "now").system == "rules"


@pytest.mark.parametrize(("turns", "sent"), [(1, 0), (4, 3), (50, 20)])
def test_the_length_of_the_history_is_a_setting(turns: int, sent: int) -> None:
    limits = Limits(context_turns=turns)
    assert build_prompt("rules", turns_before(21), "now", limits=limits).history_turns == sent
