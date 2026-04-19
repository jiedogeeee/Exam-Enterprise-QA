from __future__ import annotations

from .models import Citation


def format_citation(citation: Citation) -> str:
    if citation.source_type == "db":
        note = f".{citation.note}" if citation.note else ""
        return f"{citation.source_name}{note}（{citation.locator}）"

    locator = f" §{citation.locator}" if citation.locator else ""
    return f"{citation.source_name}{locator}"


def format_citations(citations: list[Citation]) -> str:
    if not citations:
        return ""

    if len(citations) == 1:
        return f"> 来源：{format_citation(citations[0])}"

    lines = [f"> 来源 {idx + 1}：{format_citation(citation)}" for idx, citation in enumerate(citations)]
    return "\n".join(lines)
