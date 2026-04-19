# src 目录说明

这里存放 Skill 的全部业务实现。

## 推荐实现顺序

- `config.py`
- `safety.py`
- `router.py`
- `entity_parser.py`
- `db/client.py`
- `db/queries.py`
- `kb/loader.py`
- `kb/chunker.py`
- `kb/retriever.py`
- `hybrid/promotion.py`
- `answer_builder.py`
- `citations.py`

## 子目录职责

- `db/`：数据库访问层与 SQL 模板层
- `kb/`：知识库读取、切块、检索
- `hybrid/`：跨源判断与推理逻辑
