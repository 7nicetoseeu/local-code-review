from __future__ import annotations

from pydantic import BaseModel, Field


class AnalysisResult(BaseModel):
    file_path: str = Field(..., description="分析的文件路径")
    total_lines: int = Field(..., description="总行数")
    function_count: int = Field(..., description="函数数量")
    class_count: int = Field(..., description="类数量")
    import_count: int = Field(..., description="import 语句数量")
    naming_issues: list[str] = Field(default_factory=list, description="命名规范问题")
    structure_issues: list[str] = Field(default_factory=list, description="结构/文档问题")
    overall_score: float = Field(default=0.0, description="结构质量评分 (0-100)")


class ReviewResult(BaseModel):
    logic_issues: list[str] = Field(default_factory=list, description="逻辑错误")
    bug_issues: list[str] = Field(default_factory=list, description="潜在 Bug")
    security_issues: list[str] = Field(default_factory=list, description="安全隐患")
    quality_score: float = Field(default=0.0, description="逻辑质量评分 (0-100)")
    total_issues: int = Field(default=0, description="问题总数")
