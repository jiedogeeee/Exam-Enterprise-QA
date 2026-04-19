from __future__ import annotations

from src.hybrid.promotion import evaluate_p5_to_p6, evaluate_promotion, infer_target_level
from src.models import Citation


def test_infer_target_level():
    assert infer_target_level("P4") == "P5"
    assert infer_target_level("P5") == "P6"
    assert infer_target_level("P10") is None


def test_evaluate_p5_to_p6_for_wangwu(app):
    employee = app.db_service.lookup_employee("王五").row
    reviews, perf_citation = app.db_service.get_performance_reviews("王五")
    projects, project_citation = app.db_service.list_projects_by_employee("王五")

    result = evaluate_p5_to_p6(
        employee=employee,
        reviews=reviews,
        projects=projects,
        current_date=app.config.current_date,
        citations=[
            Citation("kb", "promotion_rules.md", "晋升条件 / P5 → P6"),
            perf_citation,
            project_citation,
        ],
    )

    assert result.status == "ineligible"
    assert result.eligible is False
    assert result.current_level == "P5"
    assert result.target_level == "P6"
    assert any(check["name"] == "绩效要求" and check["passed"] is False for check in result.checks)
    assert any(check["name"] == "项目经验" and check["passed"] is False for check in result.checks)


def test_evaluate_p6_to_p7_for_zhangsan(app):
    employee = app.db_service.lookup_employee("张三").row
    reviews, perf_citation = app.db_service.get_performance_reviews("张三")
    projects, project_citation = app.db_service.list_projects_by_employee("张三")

    result = evaluate_promotion(
        employee=employee,
        reviews=reviews,
        projects=projects,
        current_date=app.config.current_date,
        citations=[
            Citation("kb", "promotion_rules.md", "晋升条件 / P6 → P7"),
            perf_citation,
            project_citation,
        ],
        target_level="P7",
    )

    assert result is not None
    assert result.current_level == "P6"
    assert result.target_level == "P7"
    assert result.status == "ineligible"
    assert any(check["name"] == "绩效要求" and check["passed"] is False for check in result.checks)
    assert any(check["name"] == "技术贡献" and check["passed"] is None for check in result.checks)


def test_evaluate_p4_to_p5_for_wushi(app):
    employee = app.db_service.lookup_employee("吴十").row
    reviews, perf_citation = app.db_service.get_performance_reviews("吴十")
    projects, project_citation = app.db_service.list_projects_by_employee("吴十")

    result = evaluate_promotion(
        employee=employee,
        reviews=reviews,
        projects=projects,
        current_date=app.config.current_date,
        citations=[
            Citation("kb", "promotion_rules.md", "晋升条件 / P4 → P5"),
            perf_citation,
            project_citation,
        ],
        target_level="P5",
    )

    assert result is not None
    assert result.current_level == "P4"
    assert result.target_level == "P5"
    assert result.status == "insufficient"
    assert any(check["name"] == "学习任务" and check["passed"] is None for check in result.checks)
