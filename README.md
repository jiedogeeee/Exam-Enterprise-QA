# Enterprise QA Skill

基于 `SQLite + Markdown KB + 规则判定` 的企业内部问答 Skill。当前实现不依赖 LLM，主链路由安全检查、实体解析、问题路由、DB 查询、KB 检索和 Hybrid 判定组成。

## 目录

```text
enterprise-qa/
├─ README.md
├─ SKILL.md
├─ skill.md
├─ requirements.txt
├─ config.yaml.example
├─ src/
│  ├─ main.py
│  ├─ formatter.py
│  ├─ responders/
│  ├─ db/
│  ├─ kb/
│  └─ hybrid/
├─ tests/
└─ scripts/
   └─ init_db.py
```

## 1. 在 Claude Code 中安装/调用

### 安装

如果项目已经在 Claude Code 当前工作区中，确保目录位于：

```text
.claude/skills/enterprise-qa/
```

关键文件必须存在：

- `SKILL.md`
- `config.yaml.example`
- `src/`
- `tests/`

如果你是手动复制到另一个项目，至少还要一起带上数据目录：

- `enterprise-qa-data/enterprise.db`
- `enterprise-qa-data/knowledge/`

### 调用

在Claude Code CLI中输入**/enterprise-qa** 初始化skill，初始化完成之后只需要自然语言沟通即可。典型问题：

- `张三的部门是什么？`
- `研发部有几个人？`
- `差旅费报销标准是什么？`
- `王五符合 P5 晋升 P6 条件吗？`
- `最近有什么事？`

如果你配置了命令式触发，也可以按下面方式手测：



```text
/enterprise-qa "张三的部门是什么？"
/enterprise-qa "差旅费报销标准是什么？"
/enterprise-qa "最近有什么事？"
```

## 2. 初始化数据库(可选)

如果 `enterprise.db` 已存在，可以跳过。

在 Skill 根目录执行：

```powershell
python .\scripts\init_db.py --force
```

默认会读取：

- `enterprise-qa-data/schema.sql`
- `enterprise-qa-data/seed_data.sql`

并生成：

- `enterprise-qa-data/enterprise.db`

如果你想指定输出位置：

```powershell
python .\scripts\init_db.py --output D:\path\to\enterprise.db --force
```

## 3. 配置

默认配置文件：

- [config.yaml.example](enterprise-qa\config.yaml.example)
- config.yaml.example 中的  database & knowledge_base 的path 要和你存储的位置一致

核心配置项：

- `database.path`
- `knowledge_base.root_path`
- `timezone`
- `current_date`
- `logging.file`

也可以用环境变量覆盖：

- `ENTERPRISE_QA_DB_PATH`
- `ENTERPRISE_QA_KB_PATH`

## 4. 本地运行

在 Skill 根目录进入 Python REPL：

```powershell
python
```

然后执行：

```python
from src.main import EnterpriseQASkill
app = EnterpriseQASkill("config.yaml.example")
print(app.answer_text("张三的部门是什么？"))
print(app.answer_text("差旅费报销标准是什么？"))
print(app.answer_text("最近有什么事？"))
```

如果是在 Windows 的 Claude Code 中执行，推荐改用固定 UTF-8 CLI 入口，避免控制台编码导致中文乱码：

```powershell
python -X utf8 -m src.cli --config config.yaml.example --question "张三的部门是什么？"
```

## 5. 运行测试

运行全量测试：

```powershell
python -m pytest .\tests -q
```

运行带覆盖率的测试：

```powershell
python -m pytest .\tests --cov=src --cov-report=term-missing --cov-report=xml:coverage.xml -q
```

输出物：

- 终端覆盖率摘要
- `coverage.xml`

## 6. 当前实现边界

- 不依赖 LLM
- DB 查询走白名单 SQL，不做 text-to-sql
- KB 检索为标题分块 + 关键词/同义词召回
- Hybrid 目前重点覆盖 `P5 -> P6` 晋升判断和近期事件摘要
- 当前员工事实以 DB 为准，会议纪要主要作为事件证据
