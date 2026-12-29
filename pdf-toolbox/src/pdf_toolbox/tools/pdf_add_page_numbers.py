"""P-22 / E-03: 添加页码（位置、格式、起始值、跳过首页、奇偶位置）。"""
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


class PageNumbersParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    position: Literal[
        "bottom-center", "bottom-right", "bottom-left", "top-center", "top-right", "top-left"
    ] = Field(default="bottom-center", description="页码位置")
    format: str = Field(
        default="{page}",
        description="页码格式，支持 {page} 当前页码与 {total} 总页数，例如 第 {page} / {total} 页",
    )
    start_at: int = Field(default=1, ge=1, description="起始页码")
    skip_first: bool = Field(default=False, description="跳过首页不编号")
    font_size: int = Field(default=10, ge=4, le=72, description="字号（磅）")
    color: str = Field(default="#333333", pattern=r"^#[0-9a-fA-F]{6}$", description="文字颜色（#RRGGBB）")
    margin_mm: float = Field(default=12.0, ge=0, le=50, description="距页面边缘的边距（毫米）")
    ranges: str | None = Field(default=None, description="限定编号的页范围；留空表示全部")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: PageNumbersParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.add_page_numbers",
        tool_version="1.0.0",
        operation="add_page_numbers",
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
        args["format"].format(page=1, total=profile.page_count)
    except (KeyError, IndexError, ValueError) as exc:
        raise ToolError(
            ErrorCode.INVALID_PARAMS,
            "format supports only {page} and {total} placeholders",
        ) from exc
    try:
        pages = resolve_pages(args["ranges"], profile.page_count) if args["ranges"] else all_pages(profile.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    if args["skip_first"]:
        pages = [p for p in pages if p != 1]
    if not pages:
        raise ToolError(ErrorCode.INVALID_PARAMS, "no pages left to number")
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_numbered.pdf"


TOOL = ToolDefinition(
    id="pdf.add_page_numbers",
    version="1.0.0",
    schema_version=1,
    title="添加页码",
    description="在页面底部或顶部添加页码，支持自定义格式、起始值、跳过首页与页范围。",
    params_model=PageNumbersParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/position"},
            {"type": "Control", "scope": "#/properties/format"},
            {"type": "Control", "scope": "#/properties/start_at"},
            {"type": "Control", "scope": "#/properties/skip_first"},
            {"type": "Control", "scope": "#/properties/font_size"},
            {"type": "Control", "scope": "#/properties/color"},
            {"type": "Control", "scope": "#/properties/margin_mm"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"add_page_numbers"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-22", "E-03"),
)
