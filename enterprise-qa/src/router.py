from __future__ import annotations

import re

from .models import IntentKind, ParsedEntities, QueryIntent, SafetyResult


HYBRID_KEYWORDS = ("符合", "是否满足", "最近有什么事", "最近", "综合判断", "晋升")
DB_KEYWORDS = (
    "部门",
    "邮箱",
    "上级",
    "迟到",
    "项目",
    "在研项目",
    "项目状态",
    "查一下",
    "员工",
    "绩效",
    "职级",
    "级别",
    "职等",
)
KB_KEYWORDS = ("制度", "规则", "报销", "年假", "病假", "技术规范", "FAQ", "全员大会", "技术同步会")
COUNT_PATTERNS = ("多少人", "几个人", "人数", "多少名", "几名", "多少个员工")
PROJECT_STATUS_PATTERNS = ("在研项目", "进行中的项目", "有哪些项目在做", "项目状态", "活跃项目")


def route_question(question: str, entities: ParsedEntities, safety: SafetyResult) -> QueryIntent:
    if not safety.allowed:
        return QueryIntent(IntentKind.INVALID, safety.reason, 1.0)

    normalized = question.replace(" ", "")

    if _is_hybrid_question(normalized):
        if "最近" in normalized:
            return QueryIntent(IntentKind.HYBRID, "命中最近事件类问题", 0.95)
        return QueryIntent(IntentKind.HYBRID, "命中规则判断类问题", 0.95)

    if _is_project_status_question(normalized, entities):
        return QueryIntent(IntentKind.DB_ONLY, "命中项目列表/状态类问题", 0.92)

    if _is_db_question(normalized, entities):
        return QueryIntent(IntentKind.DB_ONLY, "命中员工/部门/项目数据库问题", 0.9)

    if _looks_like_unknown_employee_query(normalized, entities):
        return QueryIntent(IntentKind.DB_ONLY, "命中疑似员工事实查询，但员工未识别", 0.88)

    if _is_kb_question(normalized, entities):
        return QueryIntent(IntentKind.KB_ONLY, "命中制度/会议知识问题", 0.9)

    if entities.employee_ids or entities.employee_names or entities.departments:
        return QueryIntent(IntentKind.DB_ONLY, "命中实体查询", 0.72)

    return QueryIntent(IntentKind.KB_ONLY, "默认走知识库检索", 0.5)


def _is_hybrid_question(normalized: str) -> bool:
    return any(keyword in normalized for keyword in HYBRID_KEYWORDS)


def _is_project_status_question(normalized: str, entities: ParsedEntities) -> bool:
    if any(keyword in normalized for keyword in PROJECT_STATUS_PATTERNS):
        return True
    return "项目" in normalized and "哪些" in normalized and not (entities.employee_ids or entities.employee_names)


def _is_db_question(normalized: str, entities: ParsedEntities) -> bool:
    if entities.departments and any(pattern in normalized for pattern in COUNT_PATTERNS):
        return True
    if entities.employee_ids or entities.employee_names or entities.departments:
        return any(keyword in normalized for keyword in DB_KEYWORDS + COUNT_PATTERNS)
    return False


def _is_kb_question(normalized: str, entities: ParsedEntities) -> bool:
    if entities.topics and any(topic in ("年假", "迟到", "报销", "技术规范", "会议") for topic in entities.topics):
        return True
    return any(keyword in normalized for keyword in KB_KEYWORDS)


def _looks_like_unknown_employee_query(normalized: str, entities: ParsedEntities) -> bool:
    if entities.employee_ids or entities.employee_names or entities.departments:
        return False
    patterns = (
        r"^[\u4e00-\u9fff]{2,3}是谁[？?]?$",
        r"^[\u4e00-\u9fff]{2,3}的(?:部门|上级|邮箱|绩效|职级|级别|项目).*$",
        r"^[\u4e00-\u9fff]{2,3}(?:\d{4}年)?绩效.*$",
        r"^[\u4e00-\u9fff]{2,3}.*(?:职级|级别|上级|邮箱).*$",
    )
    return any(re.match(pattern, normalized) for pattern in patterns)
