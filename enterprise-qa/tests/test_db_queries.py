from __future__ import annotations


def test_get_employee_department(app):
    data, citation = app.db_service.get_employee_department("张三")
    assert data is not None
    assert data["department"] == "研发部"
    assert citation is not None
    assert citation.source_name == "employees"


def test_get_employee_manager(app):
    data, _ = app.db_service.get_employee_manager("李四")
    assert data is not None
    assert data["manager_name"] == "CEO"


def test_get_employee_level(app):
    data, citation = app.db_service.get_employee_level("王五")
    assert data is not None
    assert data["level"] == "P5"
    assert citation is not None


def test_count_active_employees_by_department(app):
    data, _ = app.db_service.count_active_employees_by_department("研发部")
    assert data["employee_count"] == 4


def test_count_employee_lates(app):
    data, _ = app.db_service.count_employee_lates("张三", "2026-02-01", "2026-02-28")
    assert data["late_count"] == 2


def test_list_projects_by_employee(app):
    projects, citation = app.db_service.list_projects_by_employee("张三")
    assert len(projects) == 4
    assert projects[0]["project_id"] == "PRJ-001"
    assert citation is not None


def test_get_employee_performance_by_year(app):
    data, citation = app.db_service.get_employee_performance_by_year("张三", 2025)
    assert data is not None
    assert data["year"] == 2025
    assert len(data["reviews"]) == 4
    assert data["average_kpi"] == 89.25
    assert citation is not None


def test_get_employee_performance_by_year_no_data(app):
    data, citation = app.db_service.get_employee_performance_by_year("张三", 2026)
    assert data is not None
    assert data["year"] == 2026
    assert data["reviews"] == []
    assert data["average_kpi"] is None
    assert citation is not None
