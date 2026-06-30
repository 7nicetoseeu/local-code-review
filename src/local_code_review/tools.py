from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class CodeAnalyzeInput(BaseModel):
    file_path: str = Field(..., description="要分析的 Python 文件路径")


class CodeAnalyzeTool(BaseTool):
    name: str = "code_analyzer"
    description: str = (
        "使用 Python AST 模块对源代码进行静态分析。"
        "检测命名规范、结构设计、文档完整性等代码质量问题。"
        "返回格式化的分析报告，包含函数/类统计、命名问题、结构问题。"
    )
    args_schema: Type[BaseModel] = CodeAnalyzeInput

    def _run(self, file_path: str) -> str:
        path = Path(file_path)
        if not path.exists():
            return f"错误：文件 '{file_path}' 不存在"

        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()

        try:
            tree = ast.parse(source)
        except SyntaxError as e:
            return f"语法错误：{e}"

        lines = source.split("\n")
        total_lines = len(lines)

        functions: list[ast.FunctionDef] = []
        classes: list[ast.ClassDef] = []
        imports: list[ast.AST] = []
        naming_issues: list[str] = []
        structure_issues: list[str] = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.append(node)

            elif isinstance(node, ast.FunctionDef):
                functions.append(node)

                if not re.match(r"^[a-z][a-z0-9_]*$", node.name) and not node.name.startswith("__"):
                    naming_issues.append(
                        f"函数 '{node.name}' (行 {node.lineno}) 不符合 snake_case 命名规范"
                    )
                if len(node.name) <= 3 and not node.name.startswith("__"):
                    naming_issues.append(
                        f"函数 '{node.name}' (行 {node.lineno}) 命名过短，不够描述性"
                    )

                has_docstring = (
                    len(node.body) > 0
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, (ast.Constant, ast.Str))
                )
                if not has_docstring:
                    structure_issues.append(
                        f"函数 '{node.name}' (行 {node.lineno}) 缺少 docstring"
                    )

                for arg in node.args.args:
                    if arg.annotation is None and arg.arg != "self":
                        structure_issues.append(
                            f"函数 '{node.name}' 的参数 '{arg.arg}' 缺少类型注解"
                        )
                if node.returns is None and not node.name.startswith("__"):
                    structure_issues.append(
                        f"函数 '{node.name}' (行 {node.lineno}) 缺少返回值类型注解"
                    )

            elif isinstance(node, ast.ClassDef):
                classes.append(node)

                if not node.name[0].isupper():
                    naming_issues.append(
                        f"类 '{node.name}' (行 {node.lineno}) 不符合 PascalCase 命名规范"
                    )

                has_docstring = (
                    len(node.body) > 0
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, (ast.Constant, ast.Str))
                )
                if not has_docstring:
                    structure_issues.append(
                        f"类 '{node.name}' (行 {node.lineno}) 缺少 docstring"
                    )

        return self._format_report(
            file_path, total_lines, functions, classes, imports,
            naming_issues, structure_issues,
        )

    def _format_report(
        self,
        file_path: str,
        total_lines: int,
        functions: list[ast.FunctionDef],
        classes: list[ast.ClassDef],
        imports: list[ast.AST],
        naming_issues: list[str],
        structure_issues: list[str],
    ) -> str:
        parts: list[str] = []
        parts.append(f"=== {file_path} 静态分析报告 ===")
        parts.append(f"总行数: {total_lines}")
        parts.append(f"函数数量: {len(functions)}")
        parts.append(f"类数量: {len(classes)}")
        parts.append(f"import 数量: {len(imports)}")
        parts.append("")

        if functions:
            parts.append("函数列表:")
            for fn in functions:
                args_str = ", ".join(a.arg for a in fn.args.args)
                parts.append(f"  - {fn.name}({args_str}) @ 行 {fn.lineno}")
            parts.append("")

        if classes:
            parts.append("类列表:")
            for cls in classes:
                parts.append(f"  - {cls.name} @ 行 {cls.lineno}")
            parts.append("")

        if naming_issues:
            parts.append("=== 命名规范问题 ===")
            for issue in naming_issues:
                parts.append(f"  [命名] {issue}")
            parts.append("")

        if structure_issues:
            parts.append("=== 结构 / 文档问题 ===")
            for issue in structure_issues:
                parts.append(f"  [结构] {issue}")
            parts.append("")

        if not naming_issues and not structure_issues:
            parts.append("未发现明显的命名或结构问题。")

        return "\n".join(parts)
