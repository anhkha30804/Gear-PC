"""What the customer must be told about a new build, for the answers that leave it out."""

import re

from gearpc_agent.context.builds import UNKNOWN, BuildCard

NEEDS_CHECK = "needs_check"
NOT_INCLUDED = "Giá trên chỉ gồm các linh kiện trong thùng máy, chưa gồm màn hình, phụ kiện và Windows."
_SAYS_NOT_CONFIRMED = re.compile(
    # About the parts: "chưa rõ độ phân giải màn hình" does not warn about the fit.
    r"\b(?:chưa|không)\s+(?:[^\W\d]+\s+){0,3}(?:rõ|xác nhận|kiểm tra|ghi|chắc)\b[^.\n]{0,60}"
    r"\b(?:nguồn|tản nhiệt|case|tương thích|kích thước|vừa)\b"
    r"|tương thích[^.\n]{0,20}\b(?:chưa|không)\b[^.\n]{0,20}\b(?:xác nhận|rõ|chắc)\b"
    r"|không tương thích hoàn toàn",
    re.IGNORECASE,
)
_SAYS_NOT_INCLUDED = re.compile(
    r"\b(?:chưa|không|chỉ)\b[^.\n]{0,80}(?:màn hình|phụ kiện|phím|chuột|windows)", re.IGNORECASE
)
_GIVES_A_PRICE = re.compile(r"\d(?:\.\d{3}){2}|\d\s*(?:triệu|tr)\b", re.IGNORECASE)


def left_out(answer: str, build: BuildCard, *, is_first: bool, has_accessories: bool) -> list[str]:
    """Sentences to put under the answer. The LLM is told to say them itself, and forgets now and then."""
    notes = []
    if build.verdict == NEEDS_CHECK and not _SAYS_NOT_CONFIRMED.search(answer):
        unknown = [check.removeprefix(UNKNOWN).strip() for check in build.checks if check.startswith(UNKNOWN)]
        warning = f"Lưu ý: bộ {build.version} chưa được xác nhận tương thích hoàn toàn."
        notes.append(" ".join([warning, *unknown]))
    needs_scope = is_first and not has_accessories and _GIVES_A_PRICE.search(answer)
    if needs_scope and not _SAYS_NOT_INCLUDED.search(answer):
        notes.append(NOT_INCLUDED)
    return notes
