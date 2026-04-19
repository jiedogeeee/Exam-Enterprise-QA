from __future__ import annotations

import re

from .models import ParsedEntities

TOPIC_KEYWORDS = {
    "年假": ["年假", "请假"],
    "迟到": ["迟到", "扣钱", "扣款"],
    "报销": ["报销", "差旅", "差旅费", "招待费", "餐补"],
    "技术规范": ["技术规范", "技术栈", "代码规范"],
    "会议": ["全员大会", "技术同步会", "会议"],
    "绩效": ["绩效", "kpi", "KPI"],
    "晋升": ["晋升", "符合", "职级"],
}


class EntityParser:
    def __init__(
        self,
        employee_names: list[str],
        departments: list[str],
        project_names: list[str] | None = None,
    ) -> None:
        self.employee_names = sorted(employee_names, key=len, reverse=True)
        self.departments = sorted(departments, key=len, reverse=True)
        self.project_names = sorted(project_names or [], key=len, reverse=True)

    def parse(self, question: str) -> ParsedEntities:
        entities = ParsedEntities()

        entities.employee_ids = re.findall(r"EMP-\d{3}", question, re.IGNORECASE)
        entities.project_ids = re.findall(r"PRJ-\d{3}", question, re.IGNORECASE)

        for name in self.employee_names:
            if name and name in question:
                entities.employee_names.append(name)

        for department in self.departments:
            if department and department in question:
                entities.departments.append(department)

        for project_name in self.project_names:
            if project_name and project_name in question:
                entities.project_names.append(project_name)

        for topic, aliases in TOPIC_KEYWORDS.items():
            if any(alias in question for alias in aliases):
                entities.topics.append(topic)

        level_match = re.search(r"(P\d+)\s*(?:->|→|晋升|到)\s*(P\d+)", question, re.IGNORECASE)
        if level_match:
            entities.level_from = level_match.group(1).upper()
            entities.level_to = level_match.group(2).upper()

        return entities
