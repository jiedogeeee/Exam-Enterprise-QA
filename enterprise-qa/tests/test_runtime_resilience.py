from __future__ import annotations

from pathlib import Path
import json

import yaml


def test_answer_handles_runtime_error(app, monkeypatch):
    def broken_lookup(identifier):
        raise RuntimeError("db unavailable")

    monkeypatch.setattr(app.db_service, "get_employee_department", broken_lookup)
    answer = app.answer_text("张三的部门是什么？")
    assert "内部错误" in answer


def test_query_logger_writes_file(tmp_path):
    from src.main import EnterpriseQASkill

    db_path = Path("D:/桌面/interview-exam/interview-exam/enterprise-qa-data/enterprise.db")
    kb_path = Path("D:/桌面/interview-exam/interview-exam/enterprise-qa-data/knowledge")
    log_path = tmp_path / "logs" / "enterprise-qa.log"
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        yaml.safe_dump(
            {
                "database": {"type": "sqlite", "path": str(db_path)},
                "knowledge_base": {"root_path": str(kb_path), "index_type": "bm25"},
                "timezone": "Asia/Shanghai",
                "current_date": "2026-03-27",
                "logging": {"level": "INFO", "file": str(log_path)},
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    app = EnterpriseQASkill(config_path)
    app.answer_text("张三的部门是什么？")

    assert log_path.exists()
    records = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert records
    assert records[-1]["question"] == "张三的部门是什么？"
    assert records[-1]["intent"] == "DB_ONLY"
