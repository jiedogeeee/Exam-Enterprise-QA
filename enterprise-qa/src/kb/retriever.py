from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from ..models import KBChunk
from .chunker import load_and_chunk
from .synonyms import topic_terms


DOC_PRIORITY = {
    "年假": {"hr_policies.md": 10.0, "faq.md": 1.0},
    "迟到": {"hr_policies.md": 6.0},
    "报销": {"finance_rules.md": 6.0},
    "技术规范": {"tech_docs.md": 6.0},
    "会议": {
        "meeting_notes/2026-03-01-allhands.md": 6.0,
        "meeting_notes/2026-03-15-tech-sync.md": 5.0,
    },
}


class KBRetriever:
    def __init__(self, chunks: list[KBChunk]) -> None:
        self.chunks = chunks
        self._cache: dict[tuple[str, tuple[str, ...], int], list[KBChunk]] = {}

    @classmethod
    def from_root(cls, root_path: str | Path) -> "KBRetriever":
        return cls(load_and_chunk(str(root_path)))

    def search(self, question: str, topics: list[str], top_k: int = 3) -> list[KBChunk]:
        cache_key = (question, tuple(topics), top_k)
        if cache_key in self._cache:
            return self._cache[cache_key]

        tokens = self._build_tokens(question, topics)
        scored: list[KBChunk] = []

        for chunk in self.chunks:
            score = self._score_chunk(chunk, topics, tokens)
            if score > 0:
                scored.append(replace(chunk, score=score))

        scored.sort(key=lambda item: item.score, reverse=True)
        result = scored[:top_k]
        self._cache[cache_key] = result
        return result

    def _build_tokens(self, question: str, topics: list[str]) -> list[str]:
        tokens = topic_terms(topics)
        normalized_question = question.replace("？", " ").replace("?", " ").replace("，", " ").replace(",", " ")
        question_tokens = [token for token in re.split(r"\s+", normalized_question) if token]
        cn_tokens = re.findall(r"[\u4e00-\u9fffA-Za-z0-9\-]+", normalized_question)
        for token in question_tokens + cn_tokens:
            if len(token) >= 2:
                tokens.append(token)
        return list(dict.fromkeys(tokens or [question]))

    def _score_chunk(self, chunk: KBChunk, topics: list[str], tokens: list[str]) -> float:
        score = 0.0
        haystack_title = chunk.section_path.lower()
        haystack_content = chunk.content.lower()
        doc_name = chunk.doc_name.lower()

        for token in tokens:
            token_lower = token.lower()
            if token_lower in doc_name:
                score += 2.0
            if token_lower in haystack_title:
                score += 5.0
            if token_lower in haystack_content:
                score += 2.0

        for topic in topics:
            score += DOC_PRIORITY.get(topic, {}).get(chunk.doc_name, 0.0)

        if "meeting_notes/" in chunk.doc_name and any(token in haystack_content for token in ("张三", "李四", "王五", "AI 实验室", "ReMe", "智能问答")):
            score += 1.0

        return score
