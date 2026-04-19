from __future__ import annotations

import re

from ..db.services import DBService
from ..formatter import SummaryFormatter
from ..kb.retriever import KBRetriever
from ..models import AnswerPayload, AnswerType, Citation


MEETING_CHANGE_PATTERNS = ("变动", "任命", "晋升")


class KBResponder:
    def __init__(self, db_service: DBService, kb_retriever: KBRetriever, formatter: SummaryFormatter) -> None:
        self.db_service = db_service
        self.kb_retriever = kb_retriever
        self.formatter = formatter

    def answer(self, question: str, topics: list[str]) -> AnswerPayload:
        if "报销" in topics and not self._is_supported_reimbursement_question(question):
            return AnswerPayload(
                answer="未找到相关制度或知识内容。",
                citations=[],
                answer_type=AnswerType.FALLBACK,
            )

        chunks = self.kb_retriever.search(question, topics, top_k=3)
        if not chunks:
            return AnswerPayload(
                answer="未找到相关制度或知识内容。",
                citations=[],
                answer_type=AnswerType.FALLBACK,
            )

        if "会议" in topics:
            return self._answer_meeting_question(question, chunks)

        topic = self._resolve_primary_topic(topics)
        if topic is not None:
            preferred_doc = {
                "年假": "hr_policies.md",
                "迟到": "hr_policies.md",
                "报销": "finance_rules.md",
                "技术规范": "tech_docs.md",
            }.get(topic)
            chunk = self._pick_chunk(chunks, preferred_doc)
            citation = Citation("kb", chunk.doc_name, chunk.section_path)
            answer = self._build_topic_answer(topic, chunk)
            return AnswerPayload(answer=answer, citations=[citation], answer_type=AnswerType.KB)

        chunk = chunks[0]
        citation = Citation("kb", chunk.doc_name, chunk.section_path)
        answer = self._generic_kb_answer(chunk)
        return AnswerPayload(answer=answer, citations=[citation], answer_type=AnswerType.KB)

    def _answer_meeting_question(self, question: str, chunks) -> AnswerPayload:
        normalized = question.replace(" ", "")

        if any(keyword in normalized for keyword in MEETING_CHANGE_PATTERNS):
            named_event = self._extract_named_meeting_event(question, chunks)
            if named_event is not None:
                answer, citation = named_event
                return AnswerPayload(answer=answer, citations=[citation], answer_type=AnswerType.KB)

        preferred_doc = "meeting_notes/2026-03-01-allhands.md" if "全员大会" in normalized else None
        chunk = self._pick_chunk(chunks, preferred_doc) if preferred_doc else chunks[0]
        citation = Citation("kb", chunk.doc_name, chunk.section_path)

        if "全员大会" in normalized:
            return AnswerPayload(
                answer=self._build_meeting_doc_summary("meeting_notes/2026-03-01-allhands.md", "3 月全员大会"),
                citations=[citation],
                answer_type=AnswerType.KB,
            )

        if "技术同步会" in normalized:
            return AnswerPayload(
                answer=self._build_meeting_doc_summary("meeting_notes/2026-03-15-tech-sync.md", "3 月技术同步会"),
                citations=[citation],
                answer_type=AnswerType.KB,
            )

        answer = self._generic_kb_answer(chunk)
        return AnswerPayload(answer=answer, citations=[citation], answer_type=AnswerType.KB)

    def _build_meeting_doc_summary(self, doc_name: str, title: str) -> str:
        combined_lines: list[str] = []
        priority_keywords = ["ReMe 2.0", "智能问答系统", "AI 实验室", "张三", "李四", "王五", "调薪", "重构"]
        relevant_chunks = [chunk for chunk in self.kb_retriever.chunks if chunk.doc_name == doc_name]

        for keyword in priority_keywords:
            for chunk in relevant_chunks:
                if keyword in chunk.section_path:
                    section_title = chunk.section_path.split(" / ")[-1]
                    bullet = f"- {section_title}"
                    if bullet not in combined_lines:
                        combined_lines.append(bullet)
                    if len(combined_lines) >= 4:
                        break

                lines = [line.strip() for line in chunk.content.splitlines() if line.strip() and line.strip() != "---"]
                for line in lines:
                    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", line).strip()
                    if cleaned.startswith("|"):
                        table_bullet = self._table_line_to_bullet(cleaned)
                        cleaned = table_bullet or cleaned
                    cleaned = cleaned.lstrip("- ").lstrip("#").strip()
                    if keyword in cleaned:
                        bullet = f"- {cleaned}"
                        if bullet not in combined_lines:
                            combined_lines.append(bullet)
                        break
                if len(combined_lines) >= 4:
                    break
            if len(combined_lines) >= 4:
                break

        if not combined_lines:
            return self._generic_kb_answer(self._pick_chunk(relevant_chunks, doc_name))
        return self.formatter.format_bullets(f"{title}主要提到以下内容：", combined_lines)

    def _extract_named_meeting_event(self, question: str, chunks) -> tuple[str, Citation] | None:
        names = [name for name in self.db_service.employee_names() if name in question]
        if not names:
            return None

        candidate_chunks = list(chunks)
        candidate_chunks.extend(
            chunk
            for chunk in self.kb_retriever.chunks
            if chunk.doc_name.startswith("meeting_notes/") and chunk not in candidate_chunks
        )

        for name in names:
            for chunk in candidate_chunks:
                lines = [line.strip() for line in chunk.content.splitlines() if line.strip()]
                for line in lines:
                    if name not in line:
                        continue
                    cleaned = line.lstrip("- ").strip()
                    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", cleaned)
                    answer = f"会议纪要中提到：{cleaned}"
                    citation = Citation("kb", chunk.doc_name, chunk.section_path)
                    return answer, citation
        return None

    def _resolve_primary_topic(self, topics: list[str]) -> str | None:
        for topic in ("年假", "迟到", "报销", "技术规范"):
            if topic in topics:
                return topic
        return None

    def _build_topic_answer(self, topic: str, chunk) -> str:
        topic_keywords = {
            "年假": ["年假", "全薪", "5 天", "5天", "15 天", "15天"],
            "迟到": ["3 次以内", "3次以内", "4-6 次", "4-6次", "7 次以上", "7次以上", "50 元", "50元"],
            "报销": ["机票", "高铁", "酒店", "餐补", "打款", "审批"],
            "技术规范": ["Python", "Go", "FastAPI", "Gin", "覆盖率"],
        }
        intro_map = {
            "年假": "根据相关制度，年假规则如下：",
            "迟到": "根据考勤制度，迟到处理规则如下：",
            "报销": "根据财务报销制度，常见报销标准如下：",
            "技术规范": "根据技术规范文档，关键要求如下：",
        }
        limit = 5 if topic == "报销" else 4
        lines = self._extract_relevant_lines(chunk, topic_keywords[topic], limit=limit)
        if not lines:
            return self._generic_kb_answer(chunk)
        return self.formatter.format_bullets(intro_map[topic], lines)

    def _extract_relevant_lines(self, chunk, keywords: list[str], limit: int = 3) -> list[str]:
        results: list[str] = []
        seen_heads: set[str] = set()
        lines = [line.strip() for line in chunk.content.splitlines() if line.strip() and line.strip() != "---"]

        for line in lines:
            clean_line = re.sub(r"\*\*(.*?)\*\*", r"\1", line.strip())
            if clean_line.startswith("|"):
                bullet = self._table_line_to_bullet(clean_line)
                if bullet and any(keyword in clean_line for keyword in keywords):
                    head = bullet.split("：", 1)[0]
                    if bullet not in results and head not in seen_heads:
                        results.append(f"- {bullet}")
                        seen_heads.add(head)
            elif clean_line.startswith("-"):
                if any(keyword in clean_line for keyword in keywords):
                    if clean_line not in results:
                        results.append(clean_line)
            else:
                if any(keyword in clean_line for keyword in keywords):
                    bullet = f"- {clean_line}"
                    if bullet not in results:
                        results.append(bullet)

            if len(results) >= limit:
                break

        if results:
            return results[:limit]

        fallback: list[str] = []
        for line in lines:
            clean_line = re.sub(r"\*\*(.*?)\*\*", r"\1", line.strip())
            if clean_line.startswith("|"):
                bullet = self._table_line_to_bullet(clean_line)
                if bullet:
                    fallback.append(f"- {bullet}")
            elif clean_line.startswith("-"):
                fallback.append(clean_line)
            if len(fallback) >= limit:
                break
        return fallback[:limit]

    def _table_line_to_bullet(self, line: str) -> str | None:
        if set(line.replace("|", "").replace("-", "").replace(" ", "")) == set():
            return None

        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 2:
            return None

        if all(not cell or set(cell) <= {"-"} for cell in cells):
            return None

        head = cells[0]
        tail = "，".join(cell for cell in cells[1:] if cell and set(cell) != {"-"})
        if not head or not tail:
            return None
        return f"{head}：{tail}"

    def _generic_kb_answer(self, chunk) -> str:
        lines = [line.strip() for line in chunk.content.splitlines() if line.strip() and line.strip() != "---"]
        extracted: list[str] = []
        for line in lines:
            if line.startswith("|"):
                bullet = self._table_line_to_bullet(line)
                if bullet:
                    extracted.append(f"- {bullet}")
            elif line.startswith("-"):
                extracted.append(line)
            else:
                cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
                extracted.append(f"- {cleaned}")
            if len(extracted) >= 3:
                break
        return self.formatter.format_bullets("根据相关文档，关键信息如下：", extracted[:3])

    def _pick_chunk(self, chunks, preferred_doc: str | None):
        if not chunks:
            raise ValueError("chunks cannot be empty")
        if preferred_doc is None:
            return chunks[0]
        for chunk in chunks:
            if chunk.doc_name == preferred_doc:
                return chunk
        return chunks[0]

    def _is_supported_reimbursement_question(self, question: str) -> bool:
        finance_terms = (
            "差旅",
            "差旅费",
            "机票",
            "酒店",
            "餐补",
            "招待费",
            "办公用品",
            "培训费",
            "报销标准",
            "打款",
            "审批",
        )
        return any(term in question for term in finance_terms)
