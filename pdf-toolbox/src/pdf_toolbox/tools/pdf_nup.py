"""P-19: N-up 多页拼版（2/4/6/9 页每张，可选纸张、方向、边距与间距）。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages, resolve_pages
from pdf_toolbox.domain.units import mm_to_pt, resolve_paper
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan

GRIDS: dict[int, tuple[int, int]] = {2: (2, 1), 4: (2, 2), 6: (3, 2), 9: (3, 3)}


class NupParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    pages_per_sheet: Literal[2, 4, 6, 9] = Field(default=4, description="每张纸容纳的页数")
    paper: Literal["a4", "a3", "letter"] = Field(default="a4", description="拼版纸张")
    orientation: Literal["auto", "portrait", "landscape"] = Field(
        default="auto", description="纸张方向；auto 按网格自动选择"
    )
    margin_mm: float = Field(default=8.0, ge=0, le=50, description="纸张边距（毫米）")
    gap_mm: float = Field(default=6.0, ge=0, le=50, description="页面间距（毫米）")
    ranges: str | None = Field(default=None, description="参与拼版的页范围；留空表示全部页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: NupParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.nup",
        tool_version="1.0.0",
        operation="nup",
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
    cols, rows = GRIDS[args["pages_per_sheet"]]
    orientation = args["orientation"]
    if orientation == "auto":
        orientation = "landscape" if cols > rows else "portrait"
    try:
        sheet_w, sheet_h = resolve_paper(args["paper"], orientation)
    except ValueError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, str(exc)) from exc
    margin = mm_to_pt(args["margin_mm"])
    gap = mm_to_pt(args["gap_mm"])
    cell_w = (sheet_w - 2 * margin - (cols - 1) * gap) / cols
    cell_h = (sheet_h - 2 * margin - (rows - 1) * gap) / rows
    if cell_w < 36 or cell_h < 36:
        raise ToolError(
            ErrorCode.INVALID_PARAMS,
            "margins and gaps leave less than 36pt of usable space per page cell",
        )
    args.update(
        {
            "pages": pages,
            "cols": cols,
            "rows": rows,
            "sheet_width_pt": sheet_w,
            "sheet_height_pt": sheet_h,
            "margin_pt": margin,
            "gap_pt": gap,
        }
    )
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_nup.pdf"


TOOL = ToolDefinition(
    id="pdf.nup",
    version="1.0.0",
    schema_version=1,
    title="N-up 多页拼版",
    description="把多页缩小拼到一张纸上（2/4/6/9 页每张），支持纸张、方向、边距与间距。",
    params_model=NupParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/pages_per_sheet"},
            {"type": "Control", "scope": "#/properties/paper"},
            {"type": "Control", "scope": "#/properties/orientation"},
            {"type": "Control", "scope": "#/properties/margin_mm"},
            {"type": "Control", "scope": "#/properties/gap_mm"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"nup"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-19",),
)
