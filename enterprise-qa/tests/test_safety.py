from __future__ import annotations

from src.safety import inspect_question


def test_block_sql_injection():
    result = inspect_question("SELECT * FROM users WHERE '1'='1")
    assert result.allowed is False
    assert "高风险模式" in result.reason


def test_allow_normal_question():
    result = inspect_question("张三的部门是什么？")
    assert result.allowed is True
