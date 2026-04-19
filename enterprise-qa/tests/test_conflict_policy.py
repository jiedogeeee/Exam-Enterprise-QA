from __future__ import annotations

from src.hybrid.conflict_policy import choose_authoritative_source, current_fact_wins


def test_choose_current_fact_source():
    assert choose_authoritative_source("王五当前职级是什么？") == "db"


def test_choose_event_source():
    assert choose_authoritative_source("3 月全员大会提到王五有什么变动？") == "kb_event"


def test_current_fact_wins_message():
    message = current_fact_wins("职级", "P5", "P5→P6", "会议纪要")
    assert "数据库为准" in message
    assert "不同时间口径" in message
