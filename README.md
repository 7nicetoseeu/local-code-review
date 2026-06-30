# local-code-review

基于 crewAI Flow + ollama 的全本地化 3-Agent 代码审查系统。

## 架构

```
main.py → CodeReviewFlow (Flow 编排)
  ├─ @start  → Analyzer  (AST 静态分析)
  ├─ @listen → Reviewer  (逻辑/Bug/安全审查)
  ├─ @router → 条件路由   (>5 个问题则增强审查)
  └─ @listen → Reporter  (Markdown 报告生成)
```

## 快速开始

```bash
# 1. 启动 ollama
ollama serve

# 2. 配置模型（.env）
OLLAMA_MODEL=ollama/qwen3:8b

# 3. 运行
python main.py test_bad_code.py
```

## 输出示例

[example_output.md](example_output.md) — 分析 `test_bad_code.py` 的完整输出，包含 Flow 编排日志和最终 Markdown 审查报告。

## 项目结构

```
├── main.py                  # 入口
├── test_bad_code.py         # 测试用烂代码
├── example_output.md        # 运行输出示例
├── .env.example             # 配置模板
├── config/
│   ├── agents.yaml          # 3 个 Agent 角色定义
│   └── tasks.yaml           # 3 个 Task 定义
└── src/local_code_review/
    ├── flow.py              # CodeReviewFlow (编排核心)
    ├── tools.py             # CodeAnalyzeTool (AST 静态分析)
    ├── models.py            # Pydantic 输出模型
    └── config_loader.py     # 配置读取
```

## 技术栈

crewAI Flow · ollama (qwen3:8b) · AST · LiteLLM · Pydantic
