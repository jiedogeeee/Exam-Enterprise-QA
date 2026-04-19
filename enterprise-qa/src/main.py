from __future__ import annotations

from pathlib import Path

from .config import AppConfig, load_config
from .db.client import SQLiteClient
from .db.services import DBService
from .entity_parser import EntityParser
from .formatter import SummaryFormatter
from .kb.retriever import KBRetriever
from .models import AnswerPayload, AnswerType, IntentKind
from .responders import DBResponder, HybridResponder, KBResponder
from .router import route_question
from .safety import inspect_question
from .telemetry import QueryLogger
from .time_parser import parse_time_range


class EnterpriseQASkill:
    def __init__(self, config_path: str | Path | None = None) -> None:
        self.config: AppConfig = load_config(config_path)
        self.logger = QueryLogger(self.config.log_file_path)
        self.db_service = DBService(SQLiteClient(self.config.database_path))
        self.entity_parser = EntityParser(
            employee_names=self.db_service.employee_names(),
            departments=self.db_service.departments(),
            project_names=self.db_service.project_names(),
        )
        self.kb_retriever = KBRetriever.from_root(self.config.knowledge_root_path)
        self.formatter = SummaryFormatter()
        self.db_responder = DBResponder(self.db_service)
        self.kb_responder = KBResponder(self.db_service, self.kb_retriever, self.formatter)
        self.hybrid_responder = HybridResponder(
            self.config.current_date,
            self.db_service,
            self.kb_retriever,
            self.formatter,
        )

    def answer(self, question: str) -> AnswerPayload:
        safety = inspect_question(question)
        if not safety.allowed:
            payload = AnswerPayload(answer=safety.reason, citations=[], answer_type=AnswerType.FALLBACK)
            self._log_query(question, IntentKind.INVALID.value, payload, error=safety.reason)
            return payload

        try:
            entities = self.entity_parser.parse(safety.sanitized_question)
            time_range = parse_time_range(safety.sanitized_question, self.config.current_date)
            intent = route_question(safety.sanitized_question, entities, safety)
            payload = self._dispatch(intent.kind, safety.sanitized_question, entities, time_range)
            self._log_query(
                safety.sanitized_question,
                intent.kind.value,
                payload,
                topics=entities.topics,
            )
            return payload
        except Exception as exc:
            payload = AnswerPayload(
                answer="处理问题时发生内部错误，请检查配置、数据库或知识库文件。",
                citations=[],
                answer_type=AnswerType.FALLBACK,
            )
            self._log_query(question, "ERROR", payload, error=str(exc))
            return payload

    def answer_text(self, question: str) -> str:
        return self.formatter.render(self.answer(question))

    def _dispatch(self, intent_kind: IntentKind, question: str, entities, time_range) -> AnswerPayload:
        if intent_kind == IntentKind.INVALID:
            return AnswerPayload(answer="输入包含高风险模式，未执行查询", citations=[], answer_type=AnswerType.FALLBACK)
        if intent_kind == IntentKind.DB_ONLY:
            return self.db_responder.answer(question, entities, time_range)
        if intent_kind == IntentKind.KB_ONLY:
            return self.kb_responder.answer(question, entities.topics)
        return self.hybrid_responder.answer(question, entities)

    def _log_query(
        self,
        question: str,
        intent: str,
        payload: AnswerPayload,
        *,
        topics: list[str] | None = None,
        error: str | None = None,
    ) -> None:
        self.logger.log(
            {
                "question": question,
                "intent": intent,
                "answer_type": payload.answer_type.value,
                "citations": [citation.source_name for citation in payload.citations],
                "topics": topics or [],
                "error": error,
            }
        )
