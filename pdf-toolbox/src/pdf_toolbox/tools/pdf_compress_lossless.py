"""Z-02: 无损压缩（对象流/重复对象清理/内容流压缩）。"""
from __future__ import annotations

from pathlib import Path

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class CompressLosslessParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: CompressLosslessParams, ctx: PlanningContext) -> ExecutionPlan:
    plan = ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.compress_lossless",
        tool_version="1.0.0",
        operation="compress_lossless",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )
    if not plan.normalized_arguments.get("filename"):
        plan.normalized_arguments["filename"] = f"{Path(params.source.path).stem}_optimized.pdf"
    return plan


TOOL = ToolDefinition(
    id="pdf.compress_lossless",
    version="1.0.0",
    schema_version=1,
    title="无损压缩 PDF",
    description="清理重复/孤立对象并压缩内容流，不改变文本内容与图像质量。",
    params_model=CompressLosslessParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"compress_lossless"}), "guaranteed"),
    build_plan=build_plan,
    catalog_refs=("Z-02",),
)
