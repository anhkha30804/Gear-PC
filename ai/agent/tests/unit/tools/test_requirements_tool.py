import pytest

from gearpc_agent.tools.requirements import names_no_use


@pytest.mark.parametrize(
    ("messages", "nothing_said"),
    [
        (["ráp cho mình bộ máy", "25 triệu"], True),
        (["build pc tam 25tr nhe shop oi"], True),
        (["I need a PC, budget 25 million"], True),
        (["máy chơi game", "25 triệu"], False),
        (["máy văn phòng 12 triệu"], False),
        (["pc chạy AI 60 triệu"], False),
        (["máy cho bố xem phim, 10 triệu"], False),
        (["may hoc tap 15 trieu"], False),
    ],
)
def test_only_messages_that_surely_name_no_use_are_caught(messages: list[str], nothing_said: bool) -> None:
    assert names_no_use(messages) == nothing_said
