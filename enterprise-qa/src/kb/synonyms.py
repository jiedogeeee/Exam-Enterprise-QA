from __future__ import annotations

TOPIC_SYNONYMS: dict[str, list[str]] = {
    "年假": ["年假", "请假类型", "福利相关"],
    "迟到": ["迟到", "迟到规则", "扣钱", "扣款", "考勤制度"],
    "报销": ["报销", "差旅费", "差旅报销", "报销标准", "财务报销制度"],
    "技术规范": ["技术规范", "技术栈", "代码规范", "开发流程"],
    "会议": ["全员大会", "技术同步会", "会议纪要", "allhands"],
}


def topic_terms(topics: list[str]) -> list[str]:
    terms: list[str] = []
    for topic in topics:
        terms.extend(TOPIC_SYNONYMS.get(topic, [topic]))
    return list(dict.fromkeys(terms))
