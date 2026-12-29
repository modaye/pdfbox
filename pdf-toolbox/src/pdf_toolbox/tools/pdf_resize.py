"""P-18: 调整页面尺寸 / 内容缩放（纸张与方向可配置，等比放入或拉伸铺满）。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages, resolve_pages
from pdf_toolbox.domain.units import resolve_paper
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ResizeParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    paper: Literal["a4", "a3", "a5", "letter", "legal", "custom"] = Field(
        default="a4", description="目标纸张尺寸"
    )
    orientation: Literal["portrait", "landscape"] = Field(default="portrait", description="纸张方向")
    custom_width_mm: float | None = Field(default=None, description="自定义宽度（毫米，paper=custom 时必填）")
    custom_height_mm: float | None = Field(default=None, description="自定义高度（毫米，paper=custom 时必填）")
    fit: Literal["contain", "stretch"] = Field(
        default="contain", description="内容适配方式：等比放入或拉伸铺满"
    )
    ranges: str | None = Field(default=None, description="要调整的页范围；留空表示全部页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: ResizeParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.resize",
        tool_version="1.0.0",
        operation="resize_pages",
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
        width_pt, height_pt = resolve_paper(
            args["paper"], args["orientation"], args["custom_width_mm"], args["custom_height_mm"]
        )
    except ValueError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, str(exc)) from exc
    try:
        pages = resolve_pages(args["ranges"], profile.page_count) if args["ranges"] else all_pages(profile.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    args["target_width_pt"] = width_pt
    args["target_height_pt"] = height_pt
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_resized.pdf"


TOOL = ToolDefinition(
    id="pdf.resize",
    version="1.0.0",
    schema_version=1,
    title="调整页面尺寸",
    description="把选中页缩放并居中放入 A4/A3/A5/Letter/Legal 或自定义纸张，支持等比放入与拉伸铺满。",
    params_model=ResizeParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/paper"},
            {"type": "Control", "scope": "#/properties/orientation"},
            {"type": "Control", "scope": "#/properties/custom_width_mm"},
            {"type": "Control", "scope": "#/properties/custom_height_mm"},
            {"type": "Control", "scope": "#/properties/fit"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"resize_pages"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-18",),
)
