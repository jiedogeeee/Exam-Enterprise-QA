from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Any


class IntentKind(str, Enum):
    INVALID = "INVALID"
    DB_ONLY = "DB_ONLY"
    KB_ONLY = "KB_ONLY"
    HYBRID = "HYBRID"


class AnswerType(str, Enum):
    DB = "db"
    KB = "kb"
    HYBRID = "hybrid"
    FALLBACK = "fallback"


@dataclass(slots=True)
class Citation:
    source_type: str
    source_name: str
    locator: str
    note: str | None = None


@dataclass(slots=True)
class QueryIntent:
    kind: IntentKind
    reason: str
    confidence: float = 1.0


@dataclass(slots=True)
class ParsedEntities:
    employee_ids: list[str] = field(default_factory=list)
    employee_names: list[str] = field(default_factory=list)
    departments: list[str] = field(default_factory=list)
    project_ids: list[str] = field(default_factory=list)
    project_names: list[str] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)
    level_from: str | None = None
    level_to: str | None = None


@dataclass(slots=True)
class ParsedTimeRange:
    start_date: date | None = None
    end_date: date | None = None
    year: int | None = None
    month: int | None = None
    quarter: int | None = None
    is_recent: bool = False
    referenced_event: str | None = None


@dataclass(slots=True)
class AnswerPayload:
    answer: str
    citations: list[Citation]
    answer_type: AnswerType
    structured_data: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PromotionCheckResult:
    eligible: bool
    status: str
    current_level: str
    target_level: str
    checks: list[dict[str, Any]]
    summary: str
    citations: list[Citation]


@dataclass(slots=True)
class SafetyResult:
    allowed: bool
    sanitized_question: str
    reason: str = ""


@dataclass(slots=True)
class KBChunk:
    doc_name: str
    section_path: str
    content: str
    keywords: list[str] = field(default_factory=list)
    score: float = 0.0
