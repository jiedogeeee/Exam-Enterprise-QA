---
name: enterprise-qa
description: Answer enterprise internal QA questions with the existing local SQLite database, Markdown knowledge base, and deterministic rule logic. Use this skill for employee facts, policy questions, promotion checks, and recent-event summaries.
---

# Enterprise QA Skill

Use this skill when the user asks questions about the enterprise dataset in this repository.

This skill must answer by using the existing local implementation under `src/`.

Active behavior:

- Load the current configuration from `config.yaml` or `config.yaml.example`.
- Use the existing `EnterpriseQASkill` runtime to answer questions.
- Rely on the local SQLite database and Markdown knowledge base.
- Return grounded answers with citations when available.
- On Windows in Claude Code, prefer the UTF-8 CLI entrypoint instead of ad hoc `python -c` snippets:

```powershell
python -X utf8 -m src.cli --config config.yaml.example --question "question"
```

- Manual interactive usage is still allowed when you are testing locally:

```python
from src.main import EnterpriseQASkill
app = EnterpriseQASkill("config.yaml.example")
app.answer_text("question")
```

Runtime constraints:

- Do not modify source code, tests, config, or data files just to produce an answer.
- If the current implementation cannot answer, say so directly instead of patching code on the fly.
- Treat database facts as authoritative for current employee state.
- Treat meeting notes as event evidence, not as a replacement for the current database snapshot.

## Examples

- `张三的部门是什么？`
- `研发部有几个人？`
- `差旅费报销标准是什么？`
- `王五符合 P5 晋升 P6 条件吗？`
- `最近有什么事？`

## Guidelines

- Prefer the fixed CLI entrypoint `python -X utf8 -m src.cli --config config.yaml.example --question "question"` when Claude Code executes the skill.
- Use `config.yaml.example` when no project-specific `config.yaml` exists.
- Keep answers deterministic and evidence-based.
- Do not invent missing facts.
- Do not switch to an LLM-based fallback for factual answers.
