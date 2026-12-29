"""P-08: 裁剪页面（按四边边距设置 CropBox，可作用于选中页或全部页）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages, resolve_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class CropParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    margin_top_mm: float = Field(default=10.0, ge=0, le=500, description="上边距（毫米）")
    margin_bottom_mm: float = Field(default=10.0, ge=0, le=500, description="下边距（毫米）")
    margin_left_mm: float = Field(default=10.0, ge=0, le=500, description="左边距（毫米）")
    margin_right_mm: float = Field(default=10.0, ge=0, le=500, description="右边距（毫米）")
    ranges: str | None = Field(default=None, description="要裁剪的页范围；留空表示全部页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: CropParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.crop",
        tool_version="1.0.0",
        operation="crop_pages",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    try:
        pages = resolve_pages(args["ranges"], profile.page_count) if args["ranges"] else all_pages(profile.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_cropped.pdf"


TOOL = ToolDefinition(
    id="pdf.crop",
    version="1.0.0",
    schema_version=1,
    title="裁剪页面",
    description="按上/下/左/右毫米边距设置页面 CropBox，不删除底层内容，可只裁剪选中页。",
    params_model=CropParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/margin_top_mm"},
            {"type": "Control", "scope": "#/properties/margin_bottom_mm"},
            {"type": "Control", "scope": "#/properties/margin_left_mm"},
            {"type": "Control", "scope": "#/properties/margin_right_mm"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"crop_pages"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-08",),
)
