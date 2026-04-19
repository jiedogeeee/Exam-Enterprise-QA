from __future__ import annotations

from pathlib import Path


def load_markdown_documents(root_path: str | Path) -> dict[str, str]:
    root = Path(root_path)
    if not root.exists():
        raise FileNotFoundError(f"知识库目录不存在: {root}")

    documents: dict[str, str] = {}
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root).as_posix()
        documents[relative] = path.read_text(encoding="utf-8")
    return documents
