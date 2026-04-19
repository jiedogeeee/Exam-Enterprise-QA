from __future__ import annotations


def current_fact_wins(field_name: str, current_value: str, event_value: str, event_source: str) -> str:
    return (
        f"当前{field_name}以数据库为准，为{current_value}；"
        f"{event_source}中曾提到{event_value}，两者属于不同时间口径。"
    )


def choose_authoritative_source(question: str) -> str:
    normalized = question.replace(" ", "")
    if "当前" in normalized or "现在" in normalized:
        return "db"
    if "大会" in normalized or "会议" in normalized or "纪要" in normalized:
        return "kb_event"
    return "db"
