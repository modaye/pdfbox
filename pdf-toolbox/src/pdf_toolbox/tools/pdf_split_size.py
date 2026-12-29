"""P-13: 按目标文件大小拆分（每份尽量不超过设定 MB）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class SplitSizeParams(StrictModel):
    source: InputDocument = Field(description="待拆分的 PDF 文件")
    max_size_mb: float = Field(default=10.0, gt=0, le=2048, description="每个输出文件的目标大小上限（MB）")
    name_template: str = Field(
        default="{stem}_part{index:02d}.pdf",
        description="输出命名模板，支持 {stem} {index} {start} {end}",
    )
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: SplitSizeParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.split_size",
        tool_version="1.0.0",
        operation="split_size",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    profile = profiles[args["source"]["path"]]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    args["pages"] = all_pages(profile.page_count)
    args["max_bytes"] = int(args["max_size_mb"] * 1024 * 1024)


TOOL = ToolDefinition(
    id="pdf.split_size",
    version="1.0.0",
    schema_version=1,
    title="按文件大小拆分",
    description="按页顺序累积生成 PDF，使每份文件尽量不超过目标大小；单页超限时单独成文件并提示。",
    params_model=SplitSizeParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/max_size_mb"},
            {"type": "Control", "scope": "#/properties/name_template"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"split_size"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-13",),
)
