# tests 目录说明

当前目录用于放置：

- 单元测试
- 集成测试
- 公开测试用例端到端测试

## 建议分层

- `test_router.py`：问题分类
- `test_db_queries.py`：SQL 模板与参数化查询
- `test_kb_retrieval.py`：知识库检索
- `test_promotion.py`：晋升规则判定
- `test_time_parser.py`：时间语义解析
- `test_e2e_public_cases.py`：T01-T12

## 目标

- 核心模块覆盖率达到 80%+
- 每个公开测试点至少有一条自动化用例
