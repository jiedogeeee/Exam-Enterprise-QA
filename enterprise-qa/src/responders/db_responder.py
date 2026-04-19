from __future__ import annotations

import re

from ..db.services import DBService
from ..models import AnswerPayload, AnswerType, Citation


COUNT_PATTERNS = ("多少人", "几个人", "人数", "多少名", "几名", "多少个员工")
ACTIVE_PROJECT_PATTERNS = ("在研项目", "进行中的项目", "活跃项目")
LEVEL_PATTERNS = ("职级", "级别", "职等", "level")


class DBResponder:
    def __init__(self, db_service: DBService) -> None:
        self.db_service = db_service

    def answer(self, question: str, entities, time_range) -> AnswerPayload:
        identifier = self._primary_identifier(entities)
        normalized = question.replace(" ", "")
        unknown_candidate = self._extract_candidate_person_name(normalized) if identifier is None else None

        if unknown_candidate and self._is_employee_fact_query(normalized):
            return self._not_found_employee(unknown_candidate)

        if "部门" in normalized and identifier:
            data, citation = self.db_service.get_employee_department(identifier)
            if not data or not citation:
                return self._not_found_employee(identifier)
            return AnswerPayload(
                answer=f"{data['name']}的部门是{data['department']}。",
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if any(keyword in normalized for keyword in ("上级", "直属领导", "经理")) and identifier:
            data, citation = self.db_service.get_employee_manager(identifier)
            if not data or not citation:
                return self._not_found_employee(identifier)
            manager_name = data["manager_name"] or "暂无上级信息"
            return AnswerPayload(
                answer=f"{data['name']}的上级是{manager_name}。",
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if any(keyword in normalized for keyword in ("邮箱", "邮件")) and identifier:
            data, citation = self.db_service.get_employee_email(identifier)
            if not data or not citation:
                return self._not_found_employee(identifier)
            return AnswerPayload(
                answer=f"{data['name']}的邮箱是{data['email']}。",
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if any(keyword in normalized for keyword in LEVEL_PATTERNS) and identifier:
            data, citation = self.db_service.get_employee_level(identifier)
            if not data or not citation:
                return self._not_found_employee(identifier)
            return AnswerPayload(
                answer=f"{data['name']}当前职级是{data['level']}。",
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if self._is_department_count_question(normalized, entities):
            department = entities.departments[0]
            data, citation = self.db_service.count_active_employees_by_department(department)
            return AnswerPayload(
                answer=f"{department}当前有{data['employee_count']}名在职员工。",
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if self._is_active_projects_question(normalized, identifier):
            projects, citation = self.db_service.list_all_projects()
            active_projects = [project for project in projects if project["status"] == "active"]
            if not active_projects:
                return AnswerPayload(
                    answer="当前没有在研项目。",
                    citations=[citation],
                    answer_type=AnswerType.DB,
                )
            project_lines = "\n".join(f"- {project['project_id']} {project['name']}" for project in active_projects)
            return AnswerPayload(
                answer=f"当前在研项目如下：\n{project_lines}",
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if "项目" in normalized and identifier:
            projects, citation = self.db_service.list_projects_by_employee(identifier)
            if citation is None:
                return self._not_found_employee(identifier)
            employee_lookup = self.db_service.lookup_employee(identifier)
            if not projects:
                return AnswerPayload(
                    answer=f"{employee_lookup.row['name']}当前没有关联项目记录。",
                    citations=[citation],
                    answer_type=AnswerType.DB,
                )
            project_lines = "\n".join(
                f"- {project['project_id']} {project['name']}（{project['role']}）"
                for project in projects
            )
            return AnswerPayload(
                answer=f"{employee_lookup.row['name']}当前负责或参与的项目如下：\n{project_lines}",
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if self._is_performance_question(normalized) and identifier:
            performance_data, citation = self.db_service.get_employee_performance_by_year(identifier, time_range.year)
            if not performance_data or not citation:
                return self._not_found_employee(identifier)
            if not performance_data["reviews"]:
                year_label = f"{performance_data['year']} 年" if performance_data["year"] else "当前"
                return AnswerPayload(
                    answer=f"{performance_data['name']}{year_label}暂无绩效记录。",
                    citations=[citation],
                    answer_type=AnswerType.DB,
                )

            details = "；".join(
                f"{review['year']}Q{review['quarter']} KPI={review['kpi_score']}（{review['grade']}）"
                for review in performance_data["reviews"]
            )
            year_label = f"{performance_data['year']} 年"
            return AnswerPayload(
                answer=(
                    f"{performance_data['name']}{year_label}绩效如下：{details}。"
                    f" 年度平均 KPI 为 {performance_data['average_kpi']}。"
                ),
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if "迟到" in normalized and identifier and time_range.start_date and time_range.end_date:
            data, citation = self.db_service.count_employee_lates(
                identifier,
                time_range.start_date.isoformat(),
                time_range.end_date.isoformat(),
            )
            if not data or not citation:
                return self._not_found_employee(identifier)
            month_label = f"{time_range.month}月" if time_range.month else "该时间范围内"
            return AnswerPayload(
                answer=f"{data['name']}{month_label}迟到{data['late_count']}次。",
                citations=[citation],
                answer_type=AnswerType.DB,
            )

        if any(keyword in normalized for keyword in ("查一下", "查询", "查一查")) and identifier:
            lookup = self.db_service.lookup_employee(identifier)
            if not lookup.found:
                return self._not_found_employee(identifier)
            return AnswerPayload(
                answer=f"已找到员工 {lookup.row['name']}，但当前问题未指定查询字段。",
                citations=[Citation("db", "employees", f"employee_id={lookup.row['employee_id']}", None)],
                answer_type=AnswerType.DB,
            )

        return AnswerPayload(
            answer="当前未找到可执行的数据库查询意图。",
            citations=[],
            answer_type=AnswerType.FALLBACK,
        )

    def _primary_identifier(self, entities) -> str | None:
        if entities.employee_ids:
            return entities.employee_ids[0]
        if entities.employee_names:
            return entities.employee_names[0]
        return None

    def _is_department_count_question(self, normalized: str, entities) -> bool:
        return bool(entities.departments) and any(pattern in normalized for pattern in COUNT_PATTERNS)

    def _is_active_projects_question(self, normalized: str, identifier: str | None) -> bool:
        if identifier:
            return False
        if any(pattern in normalized for pattern in ACTIVE_PROJECT_PATTERNS):
            return True
        return "项目" in normalized and "哪些" in normalized and "在做" in normalized

    def _is_performance_question(self, normalized: str) -> bool:
        return any(keyword in normalized for keyword in ("绩效", "kpi", "KPI", "考核"))

    def _is_employee_fact_query(self, normalized: str) -> bool:
        return any(
            keyword in normalized
            for keyword in ("是谁", "部门", "上级", "邮箱", "绩效", "职级", "级别", "项目", "迟到")
        )

    def _extract_candidate_person_name(self, normalized: str) -> str | None:
        patterns = (
            r"^([\u4e00-\u9fff]{2,3})是谁[？?]?$",
            r"^([\u4e00-\u9fff]{2,3})的(?:部门|上级|邮箱|绩效|职级|级别|项目).*$",
            r"^([\u4e00-\u9fff]{2,3})(?:\d{4}年)?绩效.*$",
            r"^([\u4e00-\u9fff]{2,3}).*(?:职级|级别|上级|邮箱).*$",
        )
        for pattern in patterns:
            match = re.match(pattern, normalized)
            if match:
                return match.group(1)
        return None

    def _not_found_employee(self, identifier: str) -> AnswerPayload:
        return AnswerPayload(
            answer=f"未找到对应员工信息：{identifier}",
            citations=[],
            answer_type=AnswerType.FALLBACK,
        )
