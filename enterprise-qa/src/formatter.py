from __future__ import annotations

from .citations import format_citations
from .models import AnswerPayload, PromotionCheckResult


class SummaryFormatter:
    def render(self, payload: AnswerPayload) -> str:
        citation_text = format_citations(payload.citations)
        if citation_text:
            return f"{payload.answer}\n\n{citation_text}"
        return payload.answer

    def format_bullets(self, title: str, lines: list[str]) -> str:
        return f"{title}\n" + "\n".join(lines)

    def format_promotion(self, result: PromotionCheckResult, recommendations: list[str]) -> str:
        table_header = "| 条件 | 要求 | 实际情况 | 结果 |\n|------|------|----------|------|"
        table_rows = [
            f"| {check['name']} | {check['requirement']} | {check['actual']} | {self._status_symbol(check['passed'])} |"
            for check in result.checks
        ]
        recommendation_block = "\n".join(f"- {item}" for item in recommendations)
        return (
            f"结论：{result.summary}\n\n"
            f"建议：\n{recommendation_block}\n\n"
            "分析如下：\n"
            f"{table_header}\n"
            f"{chr(10).join(table_rows)}"
        )

    def _status_symbol(self, passed: bool | None) -> str:
        if passed is True:
            return "✓"
        if passed is False:
            return "✗"
        return "?"
