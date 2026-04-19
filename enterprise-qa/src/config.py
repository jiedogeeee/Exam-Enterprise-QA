from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml


@dataclass(slots=True)
class AppConfig:
    database_path: Path
    knowledge_root_path: Path
    timezone: str
    current_date: date
    llm: dict[str, Any]
    logging: dict[str, Any]
    log_file_path: Path | None


def _default_config_path() -> Path:
    skill_root = Path(__file__).resolve().parents[1]
    config_path = skill_root / "config.yaml"
    if config_path.exists():
        return config_path
    return skill_root / "config.yaml.example"


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")
    content = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(content, dict):
        raise ValueError("配置文件格式无效，顶层必须是字典")
    return content


def _resolve_path(raw_path: str, base_dir: Path) -> Path:
    path = Path(raw_path)
    if not path.is_absolute():
        path = (base_dir / path).resolve()
    return path


def _validate_paths(database_path: Path, knowledge_root_path: Path) -> None:
    if not database_path.exists():
        raise FileNotFoundError(f"数据库文件不存在: {database_path}")
    if not knowledge_root_path.exists():
        raise FileNotFoundError(f"知识库目录不存在: {knowledge_root_path}")
    if not knowledge_root_path.is_dir():
        raise NotADirectoryError(f"知识库路径不是目录: {knowledge_root_path}")


def load_config(config_path: str | Path | None = None) -> AppConfig:
    config_file = Path(config_path).resolve() if config_path else _default_config_path()
    data = _load_yaml(config_file)
    base_dir = config_file.parent

    database_cfg = data.get("database", {})
    kb_cfg = data.get("knowledge_base", {})
    logging_cfg = dict(data.get("logging", {}))

    raw_db_path = os.getenv("ENTERPRISE_QA_DB_PATH") or database_cfg.get("path")
    raw_kb_path = os.getenv("ENTERPRISE_QA_KB_PATH") or kb_cfg.get("root_path")

    if not raw_db_path:
        raise ValueError("缺少数据库路径配置: ENTERPRISE_QA_DB_PATH 或 database.path")
    if not raw_kb_path:
        raise ValueError("缺少知识库路径配置: ENTERPRISE_QA_KB_PATH 或 knowledge_base.root_path")

    database_path = _resolve_path(raw_db_path, base_dir)
    knowledge_root_path = _resolve_path(raw_kb_path, base_dir)
    _validate_paths(database_path, knowledge_root_path)

    raw_log_path = logging_cfg.get("file")
    log_file_path = _resolve_path(raw_log_path, base_dir) if raw_log_path else None

    current_date_raw = str(data.get("current_date", "2026-03-27"))
    return AppConfig(
        database_path=database_path,
        knowledge_root_path=knowledge_root_path,
        timezone=str(data.get("timezone", "Asia/Shanghai")),
        current_date=date.fromisoformat(current_date_raw),
        llm=dict(data.get("llm", {})),
        logging=logging_cfg,
        log_file_path=log_file_path,
    )
