"""C-05: PDF → 纯文本 TXT。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ExtractTextParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    join_with: Literal["form_feed", "blank_line"] = Field(
        default="form_feed", description="页间分隔符：换页符或空行"
    )
    reading_order: Literal["plain", "layout"] = Field(
        default="plain",
        description="阅读顺序：plain 为内容流顺序，layout 按版面坐标还原行列",
    )
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出 TXT 文件名")


def build_plan(params: ExtractTextParams, ctx: PlanningContext) -> ExecutionPlan:
    plan = ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.extract_text",
        tool_version="1.0.0",
        operation="extract_text",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )
    if not plan.normalized_arguments.get("filename"):
        plan.normalized_arguments["filename"] = f"{Path(params.source.path).stem}.txt"
    return plan


TOOL = ToolDefinition(
    id="pdf.extract_text",
    version="1.0.0",
    schema_version=1,
    title="PDF 转纯文本",
    description="按页提取 PDF 文字层并输出 UTF-8 文本文件；扫描件需先 OCR。",
    params_model=ExtractTextParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/join_with"},
            {"type": "Control", "scope": "#/properties/reading_order"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"extract_text"}), "balanced"),
    build_plan=build_plan,
    output_kind="text",
    catalog_refs=("C-05",),
)
