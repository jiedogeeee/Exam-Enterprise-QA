from __future__ import annotations

from .formatter import SummaryFormatter
from .models import AnswerPayload


def render_answer(payload: AnswerPayload) -> str:
    return SummaryFormatter().render(payload)
