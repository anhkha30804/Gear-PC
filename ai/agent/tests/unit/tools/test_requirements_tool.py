import pytest

from gearpc_agent.tools.requirements import asks_only_for_a_part, names_no_use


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


@pytest.mark.parametrize(
    ("messages", "only_a_part"),
    [
        (["card train AI khoảng 20 triệu"], True),
        (["chào shop", "CPU lập trình dưới 6 triệu"], True),
        (["build pc train AI 60 triệu", "card nào mạnh hơn"], False),
        (["mình có card RTX 3060 rồi, ráp phần còn lại 15 triệu"], False),
        (["chơi game nặng 30 triệu"], False),
    ],
)
def test_asking_for_a_part_is_not_asking_for_a_pc(messages: list[str], only_a_part: bool) -> None:
    assert asks_only_for_a_part(messages) is only_a_part
