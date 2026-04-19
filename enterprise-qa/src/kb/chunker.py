from __future__ import annotations

from .loader import load_markdown_documents
from ..models import KBChunk


def chunk_documents(documents: dict[str, str]) -> list[KBChunk]:
    chunks: list[KBChunk] = []

    for doc_name, content in documents.items():
        heading_stack: list[str] = []
        buffer: list[str] = []

        def flush_buffer() -> None:
            nonlocal buffer
            text = "\n".join(line for line in buffer if line.strip()).strip()
            if text:
                section_path = " / ".join(heading_stack) if heading_stack else doc_name
                keywords = [part for part in heading_stack if part]
                chunks.append(KBChunk(doc_name=doc_name, section_path=section_path, content=text, keywords=keywords))
            buffer = []

        for raw_line in content.splitlines():
            line = raw_line.rstrip()
            if line.startswith("#"):
                flush_buffer()
                level = len(line) - len(line.lstrip("#"))
                title = line[level:].strip()
                if level <= 0:
                    continue
                heading_stack = heading_stack[: level - 1]
                heading_stack.append(title)
                continue
            buffer.append(line)

        flush_buffer()

    return chunks


def load_and_chunk(root_path: str) -> list[KBChunk]:
    return chunk_documents(load_markdown_documents(root_path))
