"""P-20: 小册子拼版（Booklet Imposition，骑马订折页页序）。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.units import mm_to_pt, resolve_paper
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class BookletParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    paper: Literal["a4", "a3", "a5", "letter", "legal"] = Field(default="a4", description="拼版纸张")
    orientation: Literal["landscape", "portrait"] = Field(
        default="landscape", description="纸张方向；小册子通常为横向对折"
    )
    margin_mm: float = Field(default=10.0, ge=0, le=50, description="纸张边距（毫米）")
    gap_mm: float = Field(default=0.0, ge=0, le=50, description="左右两页之间的中缝间距（毫米）")
    pad_blank: bool = Field(default=True, description="页数不足 4 的倍数时自动补空白页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: BookletParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.booklet",
        tool_version="1.0.0",
        operation="booklet",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    page_count = profile.page_count
    if not args["pad_blank"] and page_count % 4 != 0:
        raise ToolError(
            ErrorCode.INVALID_PARAMS,
            f"booklet requires a page count divisible by 4 (got {page_count}); enable pad_blank",
        )
    try:
        sheet_w, sheet_h = resolve_paper(args["paper"], args["orientation"])
    except ValueError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, str(exc)) from exc
    margin = mm_to_pt(args["margin_mm"])
    gap = mm_to_pt(args["gap_mm"])
    cell_w = (sheet_w - 2 * margin - gap) / 2
    cell_h = sheet_h - 2 * margin
    if cell_w < 36 or cell_h < 36:
        raise ToolError(
            ErrorCode.INVALID_PARAMS,
            "margins and gaps leave less than 36pt of usable space per page cell",
        )
    padded = ((page_count + 3) // 4) * 4
    args.update(
        {
            "page_count": page_count,
            "padded_pages": padded,
            "sheets": padded // 4,
            "sheet_width_pt": sheet_w,
            "sheet_height_pt": sheet_h,
            "margin_pt": margin,
            "gap_pt": gap,
        }
    )
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_booklet.pdf"


TOOL = ToolDefinition(
    id="pdf.booklet",
    version="1.0.0",
    schema_version=1,
    title="小册子拼版",
    description="按骑马订折页规则重排页序并拼成双面小册子（每张纸 2 页），支持纸张、方向、边距、中缝与自动补白页。",
    params_model=BookletParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/paper"},
            {"type": "Control", "scope": "#/properties/orientation"},
            {"type": "Control", "scope": "#/properties/margin_mm"},
            {"type": "Control", "scope": "#/properties/gap_mm"},
            {"type": "Control", "scope": "#/properties/pad_blank"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"booklet"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-20",),
)
