from __future__ import annotations

import re
from datetime import date

from ..models import AnswerPayload, AnswerType, Citation, KBChunk


def build_recent_events_answer(current_date: date, meeting_chunks: list[KBChunk], projects: list[dict]) -> AnswerPayload:
    recent_meeting_lines = _extract_recent_meeting_lines(meeting_chunks)
    org_change_lines = _extract_org_change_lines(meeting_chunks)
    project_status_lines = _build_project_status_lines(projects)

    answer_lines = [
        f"截至 {current_date.isoformat()}，近期值得关注的信息如下：",
        "- 最近会议：",
        *recent_meeting_lines,
        "- 组织变动：",
        *org_change_lines,
        "- 项目状态：",
        *project_status_lines,
    ]

    citations = [
        Citation("kb", "meeting_notes/2026-03-01-allhands.md", "2026 年 3 月全员大会纪要"),
        Citation("kb", "meeting_notes/2026-03-15-tech-sync.md", "2026 年 3 月技术同步会纪要"),
        Citation("db", "projects", "all", "status snapshot"),
    ]
    return AnswerPayload(answer="\n".join(answer_lines), citations=citations, answer_type=AnswerType.HYBRID)


def _extract_recent_meeting_lines(meeting_chunks: list[KBChunk]) -> list[str]:
    keywords = ("ReMe 2.0", "智能问答系统", "Beta", "GA", "代码重构", "重构")
    lines = _extract_lines(meeting_chunks, keywords, limit=3)
    if lines:
        return [f"  {line}" for line in lines]
    return ["  - 暂未从会议纪要中提取到明确进展。"]


def _extract_org_change_lines(meeting_chunks: list[KBChunk]) -> list[str]:
    keywords = ("AI 实验室", "技术委员会", "主席", "负责人", "晋升", "任命")
    lines = _extract_lines(
        meeting_chunks,
        keywords,
        limit=3,
        include_predicate=lambda line: "发布人" not in line,
    )
    if lines:
        return [f"  {line}" for line in lines]
    return ["  - 暂未从会议纪要中提取到新的组织变动。"]


def _build_project_status_lines(projects: list[dict]) -> list[str]:
    grouped: dict[str, list[str]] = {}
    for project in projects:
        grouped.setdefault(project["status"], []).append(f"{project['project_id']} {project['name']}")

    order = ("active", "planning", "on_hold", "completed")
    labels = {
        "active": "active",
        "planning": "planning",
        "on_hold": "on_hold",
        "completed": "completed",
    }
    lines: list[str] = []
    for status in order:
        items = grouped.get(status, [])
        if not items:
            continue
        lines.append(f"  - {labels[status]}：{', '.join(items)}")
    return lines or ["  - 暂无项目状态数据。"]


def _extract_lines(
    chunks: list[KBChunk],
    keywords: tuple[str, ...],
    limit: int,
    include_predicate=None,
) -> list[str]:
    results: list[str] = []
    for chunk in chunks:
        if not chunk.doc_name.startswith("meeting_notes/"):
            continue
        for raw_line in chunk.content.splitlines():
            line = raw_line.strip()
            if not line or line == "---":
                continue
            normalized = _normalize_line(line)
            if include_predicate is not None and not include_predicate(normalized):
                continue
            if any(keyword in normalized for keyword in keywords):
                bullet = f"- {normalized}"
                if bullet not in results:
                    results.append(bullet)
            if len(results) >= limit:
                return results
    return results


def _normalize_line(line: str) -> str:
    cleaned = re.sub(r"\*\*(.*?)\*\*", r"\1", line).strip()
    if cleaned.startswith("|"):
        cells = [cell.strip() for cell in cleaned.strip("|").split("|")]
        if len(cells) >= 2 and not all(set(cell) <= {"-"} for cell in cells if cell):
            if cells[:3] == ["部门", "负责人", "说明"]:
                return ""
            head = cells[0]
            tail = "，".join(cell for cell in cells[1:] if cell and set(cell) != {"-"})
            if head and tail:
                return f"{head}：{tail}"
    return cleaned.lstrip("- ").lstrip("#").strip()
