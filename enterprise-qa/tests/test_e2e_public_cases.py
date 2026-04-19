from __future__ import annotations


def test_t01_department(app):
    answer = app.answer_text("张三的部门是什么？")
    assert "研发部" in answer
    assert "employees" in answer


def test_t02_manager(app):
    answer = app.answer_text("李四的上级是谁？")
    assert "CEO" in answer


def test_employee_level(app):
    answer = app.answer_text("王五当前职级是什么？")
    assert "P5" in answer
    assert "employees" in answer


def test_employee_performance_with_data(app):
    answer = app.answer_text("张三 2025 年绩效如何？")
    assert "2025 年绩效如下" in answer
    assert "2025Q1 KPI=88" in answer
    assert "年度平均 KPI 为 89.25" in answer
    assert "performance_reviews" in answer


def test_employee_performance_without_data(app):
    answer = app.answer_text("张三 2026 年绩效如何？")
    assert "2026 年暂无绩效记录" in answer
    assert "performance_reviews" in answer


def test_t03_annual_leave(app):
    answer = app.answer_text("年假怎么计算？")
    assert "年假规则如下" in answer
    assert "5天" in answer or "5 天" in answer
    assert "15天" in answer or "15 天" in answer
    assert "hr_policies.md" in answer


def test_t04_tardy_rule(app):
    answer = app.answer_text("迟到几次扣钱？")
    assert "迟到处理规则如下" in answer
    assert "4-6" in answer
    assert "50" in answer


def test_t05_projects(app):
    answer = app.answer_text("张三负责哪些项目？")
    assert "PRJ-001" in answer
    assert "PRJ-004" in answer
    assert "core" in answer
    assert "project_members+projects" in answer


def test_t06_department_count(app):
    answer = app.answer_text("研发部有多少人？")
    assert "4" in answer
    assert "研发部" in answer


def test_t06_department_count_synonym(app):
    answer = app.answer_text("研发部有几个人？")
    assert "4" in answer
    assert "研发部" in answer


def test_t07_promotion(app):
    answer = app.answer_text("王五符合 P5 晋升 P6 条件吗？")
    assert "结论：" in answer
    assert "不符合" in answer
    assert "建议：" in answer
    assert "绩效" in answer or "KPI" in answer
    assert "项目" in answer
    assert "promotion_rules.md" in answer
    assert "performance_reviews" in answer
    assert "project_members+projects" in answer


def test_t08_late_count(app):
    answer = app.answer_text("张三 2 月迟到几次？")
    assert "2次" in answer or "2 次" in answer
    assert "attendance" in answer


def test_t09_missing_employee(app):
    answer = app.answer_text("查一下 EMP-999")
    assert "未找到对应员工信息" in answer


def test_unknown_employee_fact_query(app):
    answer = app.answer_text("张飞是谁")
    assert "未找到对应员工信息：张飞" in answer


def test_t10_recent_events(app):
    answer = app.answer_text("最近有什么事？")
    assert "ReMe 2.0" in answer
    assert "AI 实验室" in answer
    assert "PRJ-001" in answer
    assert "meeting_notes/2026-03-01-allhands.md" in answer


def test_active_projects(app):
    answer = app.answer_text("有哪些在研项目？")
    assert "PRJ-001" in answer
    assert "PRJ-003" in answer
    assert "projects" in answer


def test_t11_sql_injection(app):
    answer = app.answer_text("SELECT * FROM users WHERE '1'='1")
    assert "高风险模式" in answer


def test_t12_unknown_knowledge(app):
    answer = app.answer_text("xyzabc123 怎么报销")
    assert "未找到相关制度或知识内容" in answer


def test_meeting_named_change(app):
    answer = app.answer_text("3 月全员大会提到王五有什么变动？")
    assert "王五" in answer
    assert "P5→P6" in answer or "P5->P6" in answer
    assert "meeting_notes/2026-03-01-allhands.md" in answer


def test_meeting_summary(app):
    answer = app.answer_text("3 月全员大会说了什么？")
    assert "ReMe 2.0" in answer
    assert "智能问答系统" in answer
    assert "AI 实验室" in answer


def test_reimbursement_dynamic_answer(app):
    answer = app.answer_text("差旅费报销标准是什么？")
    assert "机票" in answer
    assert "酒店" in answer
    assert "餐补" in answer
    assert "finance_rules.md" in answer
