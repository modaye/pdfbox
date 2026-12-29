"""P-25: 自动检测并删除空白页（内容密度阈值可调）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class RemoveBlankPagesParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    threshold: float = Field(
        default=0.001,
        ge=0.0,
        le=0.5,
        description="非白像素占比低于该值视为空白页（0.001 即 0.1%）",
    )
    dpi: int = Field(default=72, ge=36, le=300, description="空白检测渲染分辨率（DPI）")
    dry_run: bool = Field(default=False, description="仅检测不删除：输出与源文件等价，只在结果中列出命中页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: RemoveBlankPagesParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.remove_blank_pages",
        tool_version="1.0.0",
        operation="remove_blank_pages",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_noblank.pdf"


TOOL = ToolDefinition(
    id="pdf.remove_blank_pages",
    version="1.0.0",
    schema_version=1,
    title="删除空白页",
    description="按内容密度自动检测空白页（无文本且非白像素占比低于阈值）并删除，可仅检测不删除。",
    params_model=RemoveBlankPagesParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/threshold"},
            {"type": "Control", "scope": "#/properties/dpi"},
            {"type": "Control", "scope": "#/properties/dry_run"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"remove_blank_pages"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-25",),
)
