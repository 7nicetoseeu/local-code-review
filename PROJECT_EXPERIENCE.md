## 本地多 Agent 代码审查系统（crewAI + ollama）

**项目描述**

基于 crewAI Flow 编排框架与 ollama 本地大模型，搭建全本地化 3-Agent 代码审查系统。支持输入任意 Python 文件，由分析员→审查员→报告员三阶段流水线自动生成 Markdown 审查报告，包含按严重程度排序的修改建议和示例代码。

**技术栈**

Python · crewAI Flow（@start/@listen/@router） · ollama (qwen3:8b) · AST 静态分析 · LiteLLM · Pydantic

**架构设计**

```
main.py（入口）→ CodeReviewFlow（Flow 编排）
  ├─ @start → Analyzer Agent (CodeAnalyzeTool / AST 静态分析)
  ├─ @listen → Reviewer Agent (逻辑漏洞 / Bug / 安全隐患审查)
  ├─ @router → 条件路由 (问题数 > 5 → 增强审查; ≤ 5 → 直接报告)
  └─ @listen(or_) → Reporter Agent (Markdown 结构化报告生成)
```

**核心工作**

1. **Flow 条件路由**：使用 crewAI `@start`/`@listen`/`@router` 原生装饰器实现事件驱动的流水线编排。`@router` 根据审查阶段发现的问题数，动态决定走"直接报告"还是"增强审查"路径，两路通过 `@listen(or_())` 归一汇合，避免重复代码。

2. **真实 AST 分析工具**：基于 Python `ast` 模块开发 `CodeAnalyzeTool`，实现超过 10 项检查规则（snake_case/PascalCase 命名检测、docstring 缺失检查、类型注解完整性、单字母变量名、函数统计等），替代常见的 mock 工具。

3. **全本地模型部署**：通过 ollama 部署 qwen3:8b（8B 参数，Q4_K_M 量化，显存占用 5.2GB），crewAI 通过 LiteLLM 适配层统一对接本地模型 API。模型配置外部化到 `.env` 文件，换模型只需改一行。

4. **YAML 角色分离**：Agent 角色 / Task 描述全部写入 YAML 配置，与 Python 编排逻辑解耦，便于非开发人员调校审查策略。

**运行效果**

输入一段包含命名违规、缺 docstring、无类型注解的测试代码（14 行），系统自动完成分析→审查→路由→报告全流程，最终输出包含总体评分（0-100）、问题分级（严重/一般/建议）、逐条修改示例代码的 Markdown 报告。
