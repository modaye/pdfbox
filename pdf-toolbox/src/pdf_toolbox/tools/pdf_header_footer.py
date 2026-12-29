"""P-24: 添加页眉/页脚（文字与页码/标题/日期变量，支持奇偶页与首页不同）。"""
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


class HeaderFooterParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    header_text: str | None = Field(default=None, description="奇数页页眉；支持 {page}/{total}/{title}/{date}")
    footer_text: str | None = Field(default=None, description="奇数页页脚；支持 {page}/{total}/{title}/{date}")
    even_header_text: str | None = Field(default=None, description="偶数页页眉（需开启奇偶不同）")
    even_footer_text: str | None = Field(default=None, description="偶数页页脚（需开启奇偶不同）")
    odd_even_different: bool = Field(default=False, description="奇偶页使用不同内容")
    skip_first: bool = Field(default=False, description="跳过第一页")
    alignment: Literal["left", "center", "right"] = Field(default="center", description="水平对齐")
    margin_mm: float = Field(default=10.0, ge=0.0, le=50.0, description="距页面边缘距离（毫米）")
    font_size: int = Field(default=10, ge=6, le=36, description="字号（pt）")
    color: str = Field(default="#333333", description="文字颜色，如 #333333")
    ranges: str | None = Field(default=None, description="应用页范围；留空表示全部页")
    filename: str | None = Field(default=None, description="输出文件名")
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: HeaderFooterParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.header_footer",
        tool_version="1.0.0",
        operation="header_footer",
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
    if args["skip_first"]:
        pages = [p for p in pages if p != 1]
    if not pages:
        raise ToolError(ErrorCode.INVALID_PARAMS, "no pages selected")
    if not any(
        (args.get(k) or "").strip()
        for k in ("header_text", "footer_text", "even_header_text", "even_footer_text")
    ):
        raise ToolError(ErrorCode.INVALID_PARAMS, "at least one header or footer text is required")
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_header_footer.pdf"


TOOL = ToolDefinition(
    id="pdf.header_footer",
    version="1.0.0",
    schema_version=1,
    title="添加页眉/页脚",
    description="批量添加页眉与页脚文字，支持 {page}/{total}/{title}/{date} 变量、奇偶页不同、跳过首页与页范围。",
    params_model=HeaderFooterParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/header_text"},
            {"type": "Control", "scope": "#/properties/footer_text"},
            {"type": "Control", "scope": "#/properties/odd_even_different"},
            {"type": "Control", "scope": "#/properties/even_header_text"},
            {"type": "Control", "scope": "#/properties/even_footer_text"},
            {"type": "Control", "scope": "#/properties/skip_first"},
            {"type": "Control", "scope": "#/properties/alignment"},
            {"type": "Control", "scope": "#/properties/margin_mm"},
            {"type": "Control", "scope": "#/properties/font_size"},
            {"type": "Control", "scope": "#/properties/color"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"header_footer"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-24",),
)
