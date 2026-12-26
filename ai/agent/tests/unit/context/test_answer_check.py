import json

import pytest

from gearpc_agent.context.answer_check import check, without
from gearpc_agent.context.evidence import Evidence, collect

GPU = "Card Màn Hình MSI RTX 5060 8GB VENTUS 2X OC"
TI = "Card màn hình MSI RTX 5060 Ti 16GB GAMING TRIO"
CPU = "CPU AMD Ryzen 5 5600X (6 nhân 12 luồng) TRAY NEW"
PRODUCTS = [
    {
        "name": GPU,
        "price": 9_000_000,
        "in_stock": True,
        "specifications": {"vram_gb": 8, "tdp_watts": 145, "recommended_psu_w": 550},
        "variants": [{"stock": 4, "warranty_months": 36}],
    },
    {
        "name": TI,
        "price": 15_490_000,
        "in_stock": False,
        "specifications": {"vram_gb": 16, "tdp_watts": 180, "recommended_psu_w": 650},
        "variants": [{"stock": 0, "warranty_months": 36}],
    },
]
BUILDS = [
    {
        "version": 1,
        "total_price": 29_899_000,
        "fit": "The parts are confirmed to work together.",
        "parts": [
            {"name": CPU, "price": 3_490_000},
            {"name": GPU, "price": 9_000_000},
            {"name": "Ram Kingston Fury 16GB DDR4", "price": 1_200_000},
        ],
    },
    {
        "version": 2,
        "total_price": 26_389_000,
        "fit": "NOT fully confirmed to work together.",
        "price_compared": "3.510.000đ less than build 1",
        "parts": [{"name": "Ổ cứng SSD Kioxia 1TB NVMe", "price": 1_500_000}],
    },
]


@pytest.fixture
def cards() -> Evidence:
    return collect([("get_products", json.dumps({"products": PRODUCTS}))], ["card dưới 16 triệu, nguồn 750W"])


@pytest.fixture
def builds() -> Evidence:
    return collect([("build_pc", json.dumps({"builds": BUILDS}))], ["pc 30 triệu"])


def codes(answer: str, evidence: Evidence) -> list[str]:
    return [problem.code for problem in check(answer, evidence).problems]


@pytest.mark.parametrize(
    "answer",
    [
        "**MSI RTX 5060 8GB VENTUS** giá 9.000.000đ, VRAM 8GB, cần nguồn 550W, bảo hành 36 tháng.",
        "MSI RTX 5060 Ti 16GB đắt hơn 6.490.000đ so với bản kia.",
        "Các card dưới 16.000.000đ:\n- RTX 5060 8GB: khoảng 9 triệu\n  - VRAM 8GB\n  - Bảo hành 3 năm",
        "| | RTX 5060 8GB | RTX 5060 Ti 16GB |\n|---|---|---|\n| Giá | 9.000.000đ | 15.490.000đ |",
        "RTX 5060 Ti 16GB nhiều VRAM hơn bản 8GB, hiện hết hàng.",
        "Shop chưa có số đo FPS và hiện không có khuyến mãi nào.",
        "Bạn bấm nút trên thẻ để thêm vào giỏ.",
        "Bạn nên nâng ngân sách lên khoảng 20 triệu.",
        "| | RTX 5060 8GB |\n|---|---|\n| VRAM | 8GB (có bản 16GB giá 15.490.000đ) |",
        "Mức chênh lệch giá tại cửa hàng là 6.490.000đ.",
        "RTX 5060 Ti 16GB / 8GB có hai phiên bản.",
        "RTX 5060 8GB VENTUS thường đi với nguồn từ 700W trở lên.",
    ],
)
def test_what_the_shop_says_may_be_said(answer: str, cards: Evidence) -> None:
    assert codes(answer, cards) == []


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        ("RTX 5060 8GB giá 8.000.000đ.", "price"),
        ("RTX 5060 8GB giá khoảng 7 triệu.", "price"),
        ("RTX 5060 Ti 16GB đắt hơn 6.000.000đ.", "price"),
        ("RTX 5060 8GB VENTUS giá 15.490.000đ.", "wrong_price"),
        ("RTX 5060 8GB (15.490.000đ), RTX 5060 Ti 16GB (9.000.000đ)", "wrong_price"),
        (
            "| | RTX 5060 8GB | RTX 5060 Ti 16GB |\n|---|---|---|\n| Giá | 15.490.000đ | 15.490.000đ |",
            "wrong_price",
        ),
        ("RTX 5060 8GB VENTUS\n  - VRAM: 12GB", "spec"),
        ("RTX 5060 8GB VENTUS cần nguồn 850W.", "spec"),
        ("RTX 5060 8GB được bảo hành 60 tháng.", "stock"),
        ("RTX 5060 8GB còn 9 chiếc.", "stock"),
        ("RTX 5060 Ti 16GB GAMING TRIO đang còn hàng.", "stock"),
        ("RTX 5060 8GB chơi Cyberpunk được 90 FPS.", "benchmark"),
        ("RTX 5060 Ti 16GB nhanh hơn 20%.", "benchmark"),
        ("RTX 5060 8GB đang được tặng kèm chuột.", "promotion"),
        ("Mình đã thêm card vào giỏ hàng.", "done"),
        ("Bộ máy của bạn đã được lưu.", "done"),
        ("Hai món này hoàn toàn tương thích.", "fit"),
    ],
)
def test_what_nothing_shows_is_found(answer: str, code: str, cards: Evidence) -> None:
    assert set(codes(answer, cards)) == {code}


@pytest.mark.parametrize(
    "answer",
    [
        "**bộ 1** có tổng giá 29.899.000đ, các linh kiện hoàn toàn tương thích.",
        "**bộ 2** rẻ hơn 3.510.000đ (tổng **26.389.000đ**), dùng SSD 1TB.",
        "- **Build 2**: **26.389.000đ** (3.510.000đ less than Build 1).",
        "bộ 2 chưa được xác nhận hoàn toàn tương thích.",
        "bộ 1 dùng CPU AMD Ryzen 5 5600X, đa nhiệm mượt với 16GB RAM.",
        "Với ngân sách 30.000.000đ, bộ 1 dùng RAM 16GB.",
        "bộ 1 (3.510.000đ đắt hơn bộ 2, tổng giá 29.899.000đ) mạnh hơn.",
        "bộ 1 dùng Ryzen 5 5600X và card MSI RTX 5060 8GB. Với 6 nhân và 12 luồng, máy chạy tốt.",
        "bộ 2 (26.389.000đ): thấp hơn 3.510.000đ so với bộ 1.",
        "bộ 1 là 29.899.000đ, chưa vượt ngân sách 30.000.000đ.",
    ],
)
def test_builds_may_be_described(answer: str, builds: Evidence) -> None:
    assert codes(answer, builds) == []


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        ("**bộ 1** có tổng giá 26.389.000đ.", "wrong_price"),
        ("**bộ 2** rẻ hơn 3.110.000đ.", "price"),
        ("**bộ 1** dùng RAM 32GB.", "spec"),
        ("bộ 1 dùng Ryzen 5 5600X và card MSI RTX 5060 8GB. Với 8 nhân, máy chạy tốt.", "spec"),
        ("bộ 1 dùng CPU AMD Ryzen 5 5600X, đa nhiệm mượt với 32GB RAM.", "spec"),
        ("**bộ 2** đã được xác nhận tương thích.", "fit"),
        ("Với ngân sách 29.899.000đ, mình ráp như sau.", "wrong_price"),
    ],
)
def test_mistakes_about_builds_are_found(answer: str, code: str, builds: Evidence) -> None:
    assert codes(answer, builds) == [code]


def test_the_cart_must_hold_something_to_say_so() -> None:
    said = "Mình đã thêm 2 món vào giỏ hàng."
    full = collect([("get_cart", '{"items":[{"name":"RTX 5060","quantity":2}]}')], [])
    empty = collect([("get_cart", '{"cart":"The cart is empty."}')], [])
    assert codes(said, full) == []
    assert codes(said, empty) == ["done"]


def test_a_product_of_an_earlier_turn_is_worth_a_look() -> None:
    result = check("MSI RTX 5060 8GB VENTUS giá 9.000.000đ.", collect([], [], [GPU]))
    assert [problem.code for problem in result.problems] == ["price"]
    assert result.unread == {GPU}


def test_praise_and_general_knowledge_are_only_counted(cards: Evidence) -> None:
    result = check("Card mạnh mẽ nhất tầm giá, chơi mượt. Máy nên có nguồn 900W, main AM5.", cards)
    assert result.problems == []
    assert result.noted == {"praise": 2, "general_number": 1, "platform": 1}


def left(answer: str, evidence: Evidence) -> str:
    return without(answer, check(answer, evidence).problems)


def test_only_the_wrong_sentence_goes(cards: Evidence) -> None:
    answer = "RTX 5060 8GB giá 9.000.000đ. Card này chơi được 120 FPS. Bạn cần nguồn 550W."
    assert left(answer, cards) == "RTX 5060 8GB giá 9.000.000đ. Bạn cần nguồn 550W."


def test_a_wrong_bullet_goes_with_the_lines_under_it(cards: Evidence) -> None:
    answer = (
        "Có hai card:\n- **RTX 5060 8GB**: 8.000.000đ\n  - VRAM 8GB\n- **RTX 5060 Ti 16GB**: 15.490.000đ\n"
    )
    assert left(answer, cards) == "Có hai card:\n- **RTX 5060 Ti 16GB**: 15.490.000đ"


def test_an_introduction_to_nothing_goes_too(cards: Evidence) -> None:
    assert left("Đây là card phù hợp:\n- RTX 5060 8GB: 8.000.000đ", cards) == ""


def test_the_name_of_a_card_is_not_taken_for_a_monitor() -> None:
    build = {**BUILDS[0], "parts": [{"name": "Card Màn Hình Intel Arc A750 8GB GDDR6", "price": 6_499_000}]}
    monitor = {"kind": "monitor", "name": "Màn Hình LG 27MS570B-B (27 inch - FHD)", "price": 3_590_000}
    evidence = collect([("build_pc", json.dumps({"builds": [build], "accessories": [monitor]}))], ["pc"])
    assert codes("Bộ 1 thay card đồ họa bằng Card Màn Hình Intel Arc A750 8GB GDDR6.", evidence) == []
    assert codes("Bộ 1 có màn hình LG 27MS570B-B 32 inch.", evidence) == ["spec"]


@pytest.mark.parametrize(("first", "expected"), [("8GB", []), ("12GB", ["spec"])])
def test_two_numbers_may_compare_two_products(first: str, expected: list[str], cards: Evidence) -> None:
    answer = f"RTX 5060 8GB VENTUS yếu hơn RTX 5060 Ti 16GB về VRAM ({first} so với 16GB)."
    assert codes(answer, cards) == expected
