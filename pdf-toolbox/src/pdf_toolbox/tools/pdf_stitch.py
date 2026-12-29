"""P-21: 多页拼接为单张长页（纵向/横向，间距可调）。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages, resolve_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class StitchParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    direction: Literal["vertical", "horizontal"] = Field(
        default="vertical", description="拼接方向：vertical 上下拼接，horizontal 左右拼接"
    )
    gap_mm: float = Field(default=0.0, ge=0, le=50, description="相邻页面之间的间距（毫米）")
    background: Literal["white", "black"] = Field(default="white", description="空白区域背景色")
    ranges: str | None = Field(default=None, description="参与拼接的页范围；留空表示全部页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: StitchParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.stitch",
        tool_version="1.0.0",
        operation="stitch",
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
    if not pages:
        raise ToolError(ErrorCode.INVALID_PARAMS, "no pages selected for stitching")
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_stitched.pdf"


TOOL = ToolDefinition(
    id="pdf.stitch",
    version="1.0.0",
    schema_version=1,
    title="多页拼接长页",
    description="把多页按纵向或横向拼接成一张长页 PDF，支持间距与背景色；各页保持原始比例与居中。",
    params_model=StitchParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/direction"},
            {"type": "Control", "scope": "#/properties/gap_mm"},
            {"type": "Control", "scope": "#/properties/background"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"stitch"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-21",),
)
