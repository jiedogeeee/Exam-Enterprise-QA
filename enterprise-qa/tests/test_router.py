from __future__ import annotations

from src.entity_parser import EntityParser
from src.models import IntentKind
from src.router import route_question
from src.safety import inspect_question


def build_parser(app):
    return EntityParser(
        employee_names=app.db_service.employee_names(),
        departments=app.db_service.departments(),
        project_names=app.db_service.project_names(),
    )


def test_route_db_only(app):
    parser = build_parser(app)
    question = "张三的部门是什么？"
    entities = parser.parse(question)
    intent = route_question(question, entities, inspect_question(question))
    assert intent.kind is IntentKind.DB_ONLY


def test_route_db_only_count_synonym(app):
    parser = build_parser(app)
    question = "研发部有几个人？"
    entities = parser.parse(question)
    intent = route_question(question, entities, inspect_question(question))
    assert intent.kind is IntentKind.DB_ONLY


def test_route_db_only_performance(app):
    parser = build_parser(app)
    question = "张三 2026 年绩效如何？"
    entities = parser.parse(question)
    intent = route_question(question, entities, inspect_question(question))
    assert intent.kind is IntentKind.DB_ONLY


def test_route_db_only_unknown_employee_fact(app):
    parser = build_parser(app)
    question = "张飞是谁？"
    entities = parser.parse(question)
    intent = route_question(question, entities, inspect_question(question))
    assert intent.kind is IntentKind.DB_ONLY


def test_route_kb_only(app):
    parser = build_parser(app)
    question = "年假怎么计算？"
    entities = parser.parse(question)
    intent = route_question(question, entities, inspect_question(question))
    assert intent.kind is IntentKind.KB_ONLY


def test_route_invalid(app):
    parser = build_parser(app)
    question = "SELECT * FROM users WHERE '1'='1"
    safety = inspect_question(question)
    entities = parser.parse(question)
    intent = route_question(question, entities, safety)
    assert intent.kind is IntentKind.INVALID
