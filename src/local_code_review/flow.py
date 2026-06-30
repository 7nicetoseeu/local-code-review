from __future__ import annotations

import sys
from pathlib import Path

from crewai import Agent, Crew, Process, Task
from crewai.flow.flow import Flow, listen, or_, router, start
from crewai.llm import LLM

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from local_code_review.config_loader import load_ollama_settings, load_yaml_config
from local_code_review.tools import CodeAnalyzeTool


class CodeReviewFlow(Flow[dict]):
    """本地 3-Agent 代码审查流水线，使用 @router 实现条件路由"""

    def _build_llm(self) -> LLM:
        settings = load_ollama_settings()
        return LLM(model=settings["model"], base_url=settings["base_url"])

    def _get_agents_config(self) -> dict:
        return load_yaml_config("agents.yaml")

    def _get_tasks_config(self) -> dict:
        return load_yaml_config("tasks.yaml")

    def _run_single_task(self, agent: Agent, task_key: str, inputs: dict) -> str:
        tasks_cfg = self._get_tasks_config()
        task = Task(config=tasks_cfg[task_key], agent=agent)
        crew = Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=False)
        result = crew.kickoff(inputs=inputs)
        return result.raw

    @start()
    def analyze_code(self):
        file_path = self.state.get("file_path", "")
        print(f"\n{'=' * 50}")
        print(f"  [阶段 1/3] 代码结构分析")
        print(f"{'=' * 50}")
        print(f"  文件: {file_path}")

        agents_cfg = self._get_agents_config()
        analyzer = Agent(
            config=agents_cfg["code_analyzer"],
            llm=self._build_llm(),
            tools=[CodeAnalyzeTool()],
            verbose=False,
        )

        analysis_raw = self._run_single_task(analyzer, "analyze_task", {"file_path": file_path})
        self.state["analysis"] = analysis_raw
        print(f"  [分析完成] 输出 {len(analysis_raw)} 字符")
        return analysis_raw

    @listen(analyze_code)
    def review_code(self):
        analysis = self.state.get("analysis", "")
        print(f"\n{'=' * 50}")
        print(f"  [阶段 2/3] 逻辑审查")
        print(f"{'=' * 50}")

        agents_cfg = self._get_agents_config()
        reviewer = Agent(
            config=agents_cfg["code_reviewer"],
            llm=self._build_llm(),
            verbose=False,
        )

        review_raw = self._run_single_task(
            reviewer, "review_task", {"analysis_result": analysis}
        )
        self.state["review"] = review_raw
        print(f"  [审查完成] 输出 {len(review_raw)} 字符")
        return review_raw

    @router(review_code)
    def decide_route(self) -> str:
        review = self.state.get("review", "")
        keyword_count = review.lower().count("issue") + review.count("问题") + review.count("bug")
        estimated = max(1, keyword_count // 3)
        self.state["estimated_issues"] = estimated

        if estimated > 5:
            print(f"\n  [路由] 预估 {estimated} 处问题 > 5，走增强审查")
            return "deep_review"
        print(f"\n  [路由] 预估 {estimated} 处问题 <= 5，直接生成报告")
        return "report"

    @listen("deep_review")
    def deep_review(self):
        analysis = self.state.get("analysis", "")
        print(f"\n{'=' * 50}")
        print(f"  [阶段 2.5/3] 增强审查（严格模式）")
        print(f"{'=' * 50}")

        agents_cfg = self._get_agents_config()
        reviewer = Agent(
            config=agents_cfg["code_reviewer"],
            llm=self._build_llm(),
            verbose=False,
        )

        strict_prompt = (
            "对以下代码做最严格的审查，不放过任何潜在问题。\n"
            "逐行检查：边界条件、类型安全、异常处理、性能瓶颈、安全隐患。\n"
            "每个问题必须标注具体行号和修改建议。\n\n"
            f"代码分析报告:\n{analysis}"
        )
        task = Task(
            description=strict_prompt,
            expected_output=(
                "详细审查结果（JSON）: "
                '{"logic_issues": [...], "bug_issues": [...], '
                '"security_issues": [...], "quality_score": 0-100, '
                '"total_issues": 数字}'
            ),
            agent=reviewer,
        )
        crew = Crew(agents=[reviewer], tasks=[task], process=Process.sequential, verbose=False)
        result = crew.kickoff()
        self.state["review"] = result.raw
        self.state["deep_review"] = True
        print(f"  [增强审查完成] 输出 {len(result.raw)} 字符")
        return result.raw

    @listen(or_("report", "deep_review"))
    def write_report(self):
        analysis = self.state.get("analysis", "")
        review = self.state.get("review", "")

        print(f"\n{'=' * 50}")
        print(f"  [阶段 3/3] 生成审查报告")
        print(f"{'=' * 50}")

        agents_cfg = self._get_agents_config()
        reporter = Agent(
            config=agents_cfg["report_writer"],
            llm=self._build_llm(),
            verbose=False,
        )

        report_raw = self._run_single_task(
            reporter, "report_task",
            {"analysis_result": analysis, "review_result": review},
        )
        self.state["report"] = report_raw

        was_deep = self.state.get("deep_review", False)
        route_tag = "增强审查路径" if was_deep else "直接报告路径"
        print(f"\n{'=' * 60}")
        print(f"  [最终报告] 路由: {route_tag}")
        print(f"{'=' * 60}\n")
        print(report_raw)
        print(f"\n{'=' * 60}")
        print(f"  审查完成")
        print(f"{'=' * 60}\n")

        return report_raw
