from __future__ import annotations


def test_retrieve_annual_leave(app):
    chunks = app.kb_retriever.search("年假怎么计算？", ["年假"], top_k=3)
    assert chunks
    assert chunks[0].doc_name == "hr_policies.md"
    assert "请假类型" in chunks[0].section_path


def test_retrieve_tardy_rule(app):
    chunks = app.kb_retriever.search("迟到几次扣钱？", ["迟到"], top_k=3)
    assert chunks
    assert chunks[0].doc_name == "hr_policies.md"
    assert "迟到规则" in chunks[0].section_path


def test_unknown_knowledge_returns_fallback(app):
    answer = app.answer_text("xyzabc123 怎么报销")
    assert "未找到相关制度或知识内容" in answer
