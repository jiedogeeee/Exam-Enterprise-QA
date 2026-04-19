from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..models import Citation, PromotionCheckResult


LEVEL_SEQUENCE = ["P4", "P5", "P6", "P7", "P8", "P9", "P10"]


@dataclass(frozen=True, slots=True)
class RuleCheckTemplate:
    key: str
    name: str
    requirement: str
    evaluator: str
    params: dict[str, object]


@dataclass(frozen=True, slots=True)
class PromotionRuleTemplate:
    current_level: str
    target_level: str
    checks: tuple[RuleCheckTemplate, ...]


PROMOTION_RULES: dict[tuple[str, str], PromotionRuleTemplate] = {
    ("P4", "P5"): PromotionRuleTemplate(
        current_level="P4",
        target_level="P5",
        checks=(
            RuleCheckTemplate("service", "工作年限", "入职满 6 个月", "service_months", {"min_months": 6}),
            RuleCheckTemplate("performance", "绩效要求", "连续 2 季度评级≥B，且无 C/D 评价", "p4_to_p5_performance", {}),
            RuleCheckTemplate("learning", "学习任务", "完成导师指定任务并通过考核", "unsupported", {"actual": "当前数据未提供导师任务记录"}),
        ),
    ),
    ("P5", "P6"): PromotionRuleTemplate(
        current_level="P5",
        target_level="P6",
        checks=(
            RuleCheckTemplate("service", "工作年限", "入职满 1 年或 P5 满 2 年", "service_years_or_level_tenure", {"min_years": 1}),
            RuleCheckTemplate("performance", "绩效要求", "连续 2 季度 KPI≥85 或年度平均≥85", "performance_consecutive_or_average", {"consecutive": 2, "threshold": 85}),
            RuleCheckTemplate("projects", "项目经验", "主导或核心参与项目≥3 个，且至少 1 个完整周期", "project_roles_and_cycles", {"roles": {"lead", "core"}, "min_projects": 3, "min_completed_cycles": 1}),
            RuleCheckTemplate("incidents", "事故记录", "无重大事故", "incident_placeholder", {}),
        ),
    ),
    ("P6", "P7"): PromotionRuleTemplate(
        current_level="P6",
        target_level="P7",
        checks=(
            RuleCheckTemplate("service", "工作年限", "P6 满 2 年", "unsupported", {"actual": "当前数据未提供职级变更历史，无法核验 P6 任职时长"}),
            RuleCheckTemplate("performance", "绩效要求", "连续 4 季度 KPI≥90 或年度 2 个 S", "p6_to_p7_performance", {}),
            RuleCheckTemplate("projects", "项目经验", "主导项目≥2 个，作为技术负责人", "project_roles", {"roles": {"lead"}, "min_projects": 2}),
            RuleCheckTemplate("technical", "技术贡献", "至少 1 项技术突破/专利/论文", "unsupported", {"actual": "当前数据未提供专利、论文或技术突破记录"}),
        ),
    ),
    ("P7", "P8"): PromotionRuleTemplate(
        current_level="P7",
        target_level="P8",
        checks=(
            RuleCheckTemplate("service", "工作年限", "P7 满 3 年", "unsupported", {"actual": "当前数据未提供职级变更历史，无法核验 P7 任职时长"}),
            RuleCheckTemplate("performance", "绩效要求", "至少 2 个 S，且连续 2 年 A 以上", "p7_to_p8_performance", {}),
            RuleCheckTemplate("business", "业务贡献", "显著业务贡献，营收/效率提升≥30%", "unsupported", {"actual": "当前数据未提供营收或效率提升记录"}),
            RuleCheckTemplate("impact", "影响力", "培养 2 名以上骨干并持续技术分享", "unsupported", {"actual": "当前数据未提供团队培养或分享记录"}),
        ),
    ),
}


def infer_target_level(current_level: str) -> str | None:
    if current_level not in LEVEL_SEQUENCE:
        return None
    idx = LEVEL_SEQUENCE.index(current_level)
    if idx >= len(LEVEL_SEQUENCE) - 1:
        return None
    return LEVEL_SEQUENCE[idx + 1]


def supported_promotion_paths() -> list[str]:
    return [f"{source}->{target}" for source, target in PROMOTION_RULES]


def evaluate_promotion(
    employee: dict,
    reviews: list[dict],
    projects: list[dict],
    current_date: date,
    citations: list[Citation],
    target_level: str | None = None,
) -> PromotionCheckResult | None:
    current_level = employee["level"]
    resolved_target = target_level or infer_target_level(current_level)
    if resolved_target is None:
        return None

    template = PROMOTION_RULES.get((current_level, resolved_target))
    if template is None:
        return None

    checks = [
        _evaluate_rule_check(template_check, employee, reviews, projects, current_date)
        for template_check in template.checks
    ]
    status = _determine_status(checks)
    summary = _build_summary(employee["name"], current_level, resolved_target, status)
    return PromotionCheckResult(
        eligible=status == "eligible",
        status=status,
        current_level=current_level,
        target_level=resolved_target,
        checks=checks,
        summary=summary,
        citations=citations,
    )


def evaluate_p5_to_p6(
    employee: dict,
    reviews: list[dict],
    projects: list[dict],
    current_date: date,
    citations: list[Citation],
) -> PromotionCheckResult:
    result = evaluate_promotion(employee, reviews, projects, current_date, citations, target_level="P6")
    if result is None:
        raise ValueError("P5->P6 规则模板不存在")
    return result


def _evaluate_rule_check(template: RuleCheckTemplate, employee: dict, reviews: list[dict], projects: list[dict], current_date: date) -> dict[str, object]:
    evaluator_name = template.evaluator
    if evaluator_name == "service_months":
        passed, actual, note = _eval_service_months(employee, current_date, int(template.params["min_months"]))
    elif evaluator_name == "service_years_or_level_tenure":
        passed, actual, note = _eval_service_years_or_level_tenure(employee, current_date, float(template.params["min_years"]))
    elif evaluator_name == "performance_consecutive_or_average":
        passed, actual, note = _eval_performance_consecutive_or_average(
            reviews,
            int(template.params["consecutive"]),
            float(template.params["threshold"]),
        )
    elif evaluator_name == "p4_to_p5_performance":
        passed, actual, note = _eval_p4_to_p5_performance(reviews)
    elif evaluator_name == "p6_to_p7_performance":
        passed, actual, note = _eval_p6_to_p7_performance(reviews)
    elif evaluator_name == "p7_to_p8_performance":
        passed, actual, note = _eval_p7_to_p8_performance(reviews)
    elif evaluator_name == "project_roles":
        passed, actual, note = _eval_project_roles(projects, set(template.params["roles"]), int(template.params["min_projects"]))
    elif evaluator_name == "project_roles_and_cycles":
        passed, actual, note = _eval_project_roles_and_cycles(
            projects,
            set(template.params["roles"]),
            int(template.params["min_projects"]),
            int(template.params["min_completed_cycles"]),
        )
    elif evaluator_name == "incident_placeholder":
        passed, actual, note = _eval_incident_placeholder()
    elif evaluator_name == "unsupported":
        passed, actual, note = None, str(template.params["actual"]), "当前数据源不包含该项所需证据"
    else:
        raise ValueError(f"Unsupported evaluator: {evaluator_name}")

    return {
        "key": template.key,
        "name": template.name,
        "requirement": template.requirement,
        "actual": actual,
        "passed": passed,
        "note": note,
    }


def _determine_status(checks: list[dict[str, object]]) -> str:
    if any(check["passed"] is False for check in checks):
        return "ineligible"
    if any(check["passed"] is None for check in checks):
        return "insufficient"
    return "eligible"


def _build_summary(employee_name: str, current_level: str, target_level: str, status: str) -> str:
    if status == "eligible":
        return f"{employee_name}目前符合 {current_level}→{target_level} 晋升条件。"
    if status == "ineligible":
        return f"{employee_name}目前不符合 {current_level}→{target_level} 晋升条件。"
    return f"{employee_name}当前数据不足以完整判断是否符合 {current_level}→{target_level} 晋升条件。"


def _eval_service_months(employee: dict, current_date: date, min_months: int) -> tuple[bool, str, str]:
    hire_date = date.fromisoformat(employee["hire_date"])
    months_of_service = round((current_date - hire_date).days / 30.4, 1)
    return months_of_service >= min_months, f"{months_of_service} 个月", "基于 hire_date 计算"


def _eval_service_years_or_level_tenure(employee: dict, current_date: date, min_years: float) -> tuple[bool | None, str, str]:
    hire_date = date.fromisoformat(employee["hire_date"])
    years_of_service = round((current_date - hire_date).days / 365, 1)
    if years_of_service >= min_years:
        return True, f"入职 {years_of_service} 年", "当前仅能验证入职年限，未提供职级任职历史"
    return None, f"入职 {years_of_service} 年", "未提供职级任职历史，无法判断是否已在当前职级满 2 年"


def _eval_performance_consecutive_or_average(reviews: list[dict], consecutive_count: int, threshold: float) -> tuple[bool | None, str, str]:
    if not reviews:
        return None, "未找到绩效数据", "缺少绩效记录"

    consecutive_passed, consecutive_detail = _has_consecutive_reviews(reviews, consecutive_count, threshold)
    annual_avg = _annual_average(reviews)
    annual_avg_passed = annual_avg is not None and annual_avg >= threshold
    actual = f"连续季度：{consecutive_detail}；年度平均：{annual_avg if annual_avg is not None else '无数据'}"
    return consecutive_passed or annual_avg_passed, actual, "优先检查连续季度，再检查年度平均兜底条件"


def _eval_p4_to_p5_performance(reviews: list[dict]) -> tuple[bool | None, str, str]:
    if len(reviews) < 2:
        return None, "绩效记录不足 2 个季度", "无法验证连续两季度评级"

    ordered = sorted(reviews, key=lambda item: (item["year"], item["quarter"]))
    for previous, current in zip(ordered, ordered[1:]):
        if not _is_consecutive(previous["year"], previous["quarter"], current["year"], current["quarter"]):
            continue
        grades = {str(previous["grade"]).upper(), str(current["grade"]).upper()}
        detail = f"{previous['year']}Q{previous['quarter']}={previous['grade']}, {current['year']}Q{current['quarter']}={current['grade']}"
        if grades.intersection({"C", "D"}):
            return False, detail, "存在 C/D 评价"
        if all(_grade_rank(review["grade"]) >= _grade_rank("B") for review in (previous, current)):
            return True, detail, "满足连续两季度评级不低于 B"

    actual = ", ".join(f"{item['year']}Q{item['quarter']}={item['grade']}" for item in ordered)
    return False, actual, "未找到满足条件的连续两季度评级"


def _eval_p6_to_p7_performance(reviews: list[dict]) -> tuple[bool | None, str, str]:
    if not reviews:
        return None, "未找到绩效数据", "缺少绩效记录"

    consecutive_passed, consecutive_detail = _has_consecutive_reviews(reviews, 4, 90)
    s_count = sum(1 for item in reviews if str(item["grade"]).upper() == "S")
    annual_detail = f"S 评级数量={s_count}"
    passed = consecutive_passed or s_count >= 2
    actual = f"连续季度：{consecutive_detail}；{annual_detail}"
    return passed, actual, "支持连续 4 季度 KPI≥90 或现有年度内至少 2 个 S"


def _eval_p7_to_p8_performance(reviews: list[dict]) -> tuple[bool | None, str, str]:
    if not reviews:
        return None, "未找到绩效数据", "缺少绩效记录"

    years = sorted({int(item["year"]) for item in reviews})
    if len(years) < 2:
        s_count = sum(1 for item in reviews if str(item["grade"]).upper() == "S")
        return None, f"现有年份={years}；S 评级数量={s_count}", "规则要求连续 2 年绩效记录，当前数据不足"

    grade_by_year = {
        year: [str(item["grade"]).upper() for item in reviews if int(item["year"]) == year]
        for year in years
    }
    top_two_years = years[-2:]
    s_count = sum(grade == "S" for year in top_two_years for grade in grade_by_year[year])
    all_a_or_above = all(grade in {"A", "S"} for year in top_two_years for grade in grade_by_year[year])
    actual = f"近两年={top_two_years}；S 评级数量={s_count}；近两年是否均为 A 以上={all_a_or_above}"
    return s_count >= 2 and all_a_or_above, actual, "基于现有两年绩效数据判断"


def _eval_project_roles(projects: list[dict], roles: set[str], min_projects: int) -> tuple[bool, str, str]:
    matched = [project for project in projects if project["role"] in roles]
    detail = ", ".join(f"{item['project_id']}({item['role']})" for item in matched) or "无"
    return len(matched) >= min_projects, f"{len(matched)} 个（{detail}）", f"按角色 {sorted(roles)} 统计"


def _eval_project_roles_and_cycles(projects: list[dict], roles: set[str], min_projects: int, min_completed_cycles: int) -> tuple[bool, str, str]:
    matched = [project for project in projects if project["role"] in roles]
    completed = [project for project in matched if project.get("status") == "completed"]
    detail = ", ".join(f"{item['project_id']}({item['role']})" for item in matched) or "无"
    actual = f"{len(matched)} 个（{detail}）；完整周期项目 {len(completed)} 个"
    passed = len(matched) >= min_projects and len(completed) >= min_completed_cycles
    return passed, actual, "完整周期按已完成项目统计"


def _eval_incident_placeholder() -> tuple[bool | None, str, str]:
    return None, "当前数据未提供事故记录", "无法核验重大事故项"


def _is_consecutive(prev_year: int, prev_quarter: int, year: int, quarter: int) -> bool:
    if prev_year == year and prev_quarter + 1 == quarter:
        return True
    return prev_quarter == 4 and year == prev_year + 1 and quarter == 1


def _has_consecutive_reviews(reviews: list[dict], required_count: int, threshold: float) -> tuple[bool, str]:
    ordered = sorted(reviews, key=lambda item: (item["year"], item["quarter"]))
    if len(ordered) < required_count:
        actual = ", ".join(f"{item['year']}Q{item['quarter']}={item['kpi_score']}" for item in ordered)
        return False, actual or "无数据"

    for start in range(len(ordered) - required_count + 1):
        window = ordered[start:start + required_count]
        if all(
            _is_consecutive(window[idx]["year"], window[idx]["quarter"], window[idx + 1]["year"], window[idx + 1]["quarter"])
            for idx in range(len(window) - 1)
        ) and all(float(item["kpi_score"]) >= threshold for item in window):
            detail = ", ".join(f"{item['year']}Q{item['quarter']}={item['kpi_score']}" for item in window)
            return True, detail

    actual = ", ".join(f"{item['year']}Q{item['quarter']}={item['kpi_score']}" for item in ordered)
    return False, actual


def _annual_average(reviews: list[dict]) -> float | None:
    if not reviews:
        return None
    return round(sum(float(item["kpi_score"]) for item in reviews) / len(reviews), 2)


def _grade_rank(grade: str) -> int:
    ranking = {"S": 4, "A": 3, "B": 2, "C": 1, "D": 0}
    return ranking.get(str(grade).upper(), -1)
