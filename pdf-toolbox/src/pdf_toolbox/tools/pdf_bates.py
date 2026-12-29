"""P-23: 添加 Bates 编号（前缀 + 递增位数 + 后缀，批量一致）。"""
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


class BatesParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    prefix: str = Field(default="", max_length=40, description="编号前缀，例如 ABC-")
    suffix: str = Field(default="", max_length=40, description="编号后缀")
    start: int = Field(default=1, ge=0, description="起始编号")
    digits: int = Field(default=6, ge=1, le=12, description="数字位数（不足前补零）")
    position: Literal[
        "bottom-center", "bottom-right", "bottom-left", "top-center", "top-right", "top-left"
    ] = Field(default="bottom-right", description="编号位置")
    font_size: int = Field(default=9, ge=4, le=72, description="字号（磅）")
    color: str = Field(default="#000000", pattern=r"^#[0-9a-fA-F]{6}$", description="文字颜色（#RRGGBB）")
    margin_mm: float = Field(default=12.0, ge=0, le=50, description="距页面边缘的边距（毫米）")
    ranges: str | None = Field(default=None, description="限定编号的页范围；留空表示全部")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: BatesParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.bates",
        tool_version="1.0.0",
        operation="bates",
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
        raise ToolError(ErrorCode.INVALID_PARAMS, "no pages selected for bates numbering")
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_bates.pdf"


TOOL = ToolDefinition(
    id="pdf.bates",
    version="1.0.0",
    schema_version=1,
    title="添加 Bates 编号",
    description="为每页添加法律文书常用的 Bates 编号（前缀 + 固定位数递增数字 + 后缀），支持位置、字号、颜色与页范围。",
    params_model=BatesParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/prefix"},
            {"type": "Control", "scope": "#/properties/suffix"},
            {"type": "Control", "scope": "#/properties/start"},
            {"type": "Control", "scope": "#/properties/digits"},
            {"type": "Control", "scope": "#/properties/position"},
            {"type": "Control", "scope": "#/properties/font_size"},
            {"type": "Control", "scope": "#/properties/color"},
            {"type": "Control", "scope": "#/properties/margin_mm"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"bates"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-23",),
)
