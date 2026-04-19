from __future__ import annotations

from datetime import date

from ..db.services import DBService
from ..formatter import SummaryFormatter
from ..hybrid.conflict_policy import choose_authoritative_source, current_fact_wins
from ..hybrid.promotion import evaluate_promotion, infer_target_level, supported_promotion_paths
from ..hybrid.recent_events import build_recent_events_answer
from ..kb.retriever import KBRetriever
from ..models import AnswerPayload, AnswerType, Citation, PromotionCheckResult


class HybridResponder:
    def __init__(
        self,
        current_date: date,
        db_service: DBService,
        kb_retriever: KBRetriever,
        formatter: SummaryFormatter,
    ) -> None:
        self.current_date = current_date
        self.db_service = db_service
        self.kb_retriever = kb_retriever
        self.formatter = formatter

    def answer(self, question: str, entities) -> AnswerPayload:
        normalized = question.replace(" ", "")

        if "最近" in normalized:
            projects, _ = self.db_service.list_all_projects()
            return build_recent_events_answer(self.current_date, self.kb_retriever.chunks, projects)

        if "晋升" in normalized or "符合" in normalized:
            identifier = self._primary_identifier(entities)
            if not identifier:
                return AnswerPayload(
                    answer="当前数据不足以支持明确判断。",
                    citations=[],
                    answer_type=AnswerType.FALLBACK,
                )
            return self._answer_promotion(question, identifier, entities)

        return AnswerPayload(
            answer="当前数据不足以支持明确判断。",
            citations=[],
            answer_type=AnswerType.FALLBACK,
        )

    def _primary_identifier(self, entities) -> str | None:
        if entities.employee_ids:
            return entities.employee_ids[0]
        if entities.employee_names:
            return entities.employee_names[0]
        return None

    def _answer_promotion(self, question: str, identifier: str, entities) -> AnswerPayload:
        lookup = self.db_service.lookup_employee(identifier)
        if not lookup.found or not lookup.row:
            return AnswerPayload(
                answer=f"未找到对应员工信息：{identifier}",
                citations=[],
                answer_type=AnswerType.FALLBACK,
            )

        employee = lookup.row
        reviews, perf_citation = self.db_service.get_performance_reviews(identifier)
        projects, project_citation = self.db_service.list_projects_by_employee(identifier)
        target_level = entities.level_to or infer_target_level(employee["level"])

        if target_level is None:
            return AnswerPayload(
                answer=f"当前无法确定 {employee['name']} 的目标晋升级别。",
                citations=[],
                answer_type=AnswerType.FALLBACK,
            )

        rule_citation = Citation("kb", "promotion_rules.md", f"晋升条件 / {employee['level']} → {target_level}")
        result = evaluate_promotion(
            employee=employee,
            reviews=reviews,
            projects=projects,
            current_date=self.current_date,
            citations=[rule_citation] + [c for c in (perf_citation, project_citation) if c is not None],
            target_level=target_level,
        )

        if result is None:
            source_choice = choose_authoritative_source(question)
            detail = current_fact_wins("职级", employee["level"], employee["level"], "数据库")
            supported = "、".join(supported_promotion_paths())
            return AnswerPayload(
                answer=(
                    f"当前未实现 {employee['level']}→{target_level} 的规则模板。"
                    f" 当前来源选择为 {source_choice}，{detail}。"
                    f" 已支持的晋升路径：{supported}。"
                ),
                citations=[rule_citation],
                answer_type=AnswerType.HYBRID,
            )

        recommendations = self._build_promotion_recommendations(result)
        answer = self.formatter.format_promotion(result, recommendations)
        return AnswerPayload(
            answer=answer,
            citations=result.citations,
            answer_type=AnswerType.HYBRID,
        )

    def _build_promotion_recommendations(self, result: PromotionCheckResult) -> list[str]:
        if result.status == "eligible":
            return [
                "可以开始准备晋升材料，并按制度进入提名与评审流程。",
                "提交材料时同步附上绩效记录、项目经历和补充证明。",
            ]

        recommendations: list[str] = []
        failed_names = [check["name"] for check in result.checks if check["passed"] is False]
        unknown_names = [check["name"] for check in result.checks if check["passed"] is None]

        if failed_names:
            recommendations.append(f"当前主要短板在：{'、'.join(failed_names)}。")
        if unknown_names:
            recommendations.append(f"以下条件缺少充分证据：{'、'.join(unknown_names)}。")

        for check in result.checks:
            check_name = str(check["name"])
            if check["passed"] is False:
                if "工作年限" in check_name:
                    recommendations.append("补足任职时长后再发起晋升申请。")
                elif "绩效" in check_name:
                    recommendations.append("优先提升连续季度 KPI，或补齐更长时间范围的高绩效记录。")
                elif "项目" in check_name:
                    recommendations.append("争取以 lead 或 core 角色参与更多项目，并补足完整周期项目经历。")
                elif "事故" in check_name:
                    recommendations.append("补齐事故记录核验材料，确保不存在否决项。")
            elif check["passed"] is None:
                if "学习任务" in check_name:
                    recommendations.append("补充导师任务完成记录和考核结果。")
                elif "技术贡献" in check_name:
                    recommendations.append("补充专利、论文或关键技术突破材料。")
                elif "业务贡献" in check_name:
                    recommendations.append("补充营收提升、效率提升等业务贡献证明。")
                elif "影响力" in check_name:
                    recommendations.append("补充团队培养、技术分享和骨干带教记录。")
                elif "工作年限" in check_name:
                    recommendations.append("补充职级变更历史，以核验当前职级任职时长。")
                elif "事故" in check_name:
                    recommendations.append("补充事故记录或审批系统导出结果。")

        if not recommendations:
            recommendations.append("当前条件基本满足，可准备晋升申请材料。")
        return recommendations
