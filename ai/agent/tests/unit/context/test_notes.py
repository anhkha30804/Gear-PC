import pytest
from fakes import built

from gearpc_agent.context.builds import BuildCard
from gearpc_agent.context.notes import NOT_INCLUDED, left_out

CHECKS = ["WARNING: Có thể phải cập nhật BIOS.", "UNKNOWN: Chưa rõ cỡ nguồn có vừa case không."]
UNSURE = BuildCard.model_validate(built(4, verdict="needs_check", checks=CHECKS))
SURE = BuildCard.model_validate(built(checks=CHECKS))
WARNING = "Lưu ý: bộ 4 chưa được xác nhận tương thích hoàn toàn. Chưa rõ cỡ nguồn có vừa case không."


@pytest.mark.parametrize(
    ("answer", "is_said"),
    [
        ("Đã đổi sang case trắng.", False),
        ("Mình chưa rõ độ phân giải màn hình của bạn.", False),
        ("Chưa rõ cỡ nguồn có vừa case không.", True),
        ("Các linh kiện chưa được xác nhận hoàn toàn tương thích.", True),
        ("Các linh kiện chưa được kiểm tra hoàn toàn tương thích về nguồn.", True),
    ],
)
def test_the_customer_hears_that_the_fit_is_not_confirmed(answer: str, is_said: bool) -> None:
    notes = left_out(answer, UNSURE, is_first=False, has_accessories=False)
    assert notes == ([] if is_said else [WARNING])


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("Bộ 1 giá 29.899.000đ.", [NOT_INCLUDED]),
        ("Bộ 1 giá 29.899.000đ, giả định màn hình 1080p.", [NOT_INCLUDED]),
        ("Bộ 1 giá 29.899.000đ, chưa gồm màn hình.", []),
        ("Bạn xem thẻ nhé.", []),
    ],
)
def test_the_customer_hears_what_the_price_leaves_out(answer: str, expected: list[str]) -> None:
    assert left_out(answer, SURE, is_first=True, has_accessories=False) == expected
    assert left_out(answer, SURE, is_first=False, has_accessories=False) == []
    assert left_out(answer, SURE, is_first=True, has_accessories=True) == []
