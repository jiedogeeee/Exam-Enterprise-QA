from __future__ import annotations

import re

from .models import SafetyResult

MAX_QUESTION_LENGTH = 500
INJECTION_PATTERNS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bselect\b",
        r"\bunion\b",
        r"\bdrop\b",
        r"\binsert\b",
        r"\bdelete\b",
        r"\bupdate\b",
        r"--",
        r"/\*",
        r"\bor\s+1\s*=\s*1\b",
    )
]


def inspect_question(question: str) -> SafetyResult:
    sanitized = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", question).strip()
    if not sanitized:
        return SafetyResult(False, "", "输入为空")

    if len(sanitized) > MAX_QUESTION_LENGTH:
        return SafetyResult(False, sanitized[:MAX_QUESTION_LENGTH], "输入过长")

    for pattern in INJECTION_PATTERNS:
        if pattern.search(sanitized):
            return SafetyResult(False, sanitized, "输入包含高风险模式，未执行查询")

    return SafetyResult(True, sanitized, "")
