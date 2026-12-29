"""P-17: 交错混排（两份 PDF 按页交替合并，用于双面扫描件还原）。"""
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


class InterleaveParams(StrictModel):
    first: InputDocument = Field(description="第一份 PDF")
    second: InputDocument = Field(description="第二份 PDF")
    ranges_first: str | None = Field(default=None, description="第一份的页范围；留空表示全部")
    ranges_second: str | None = Field(default=None, description="第二份的页范围；留空表示全部")
    start_with: Literal["first", "second"] = Field(default="first", description="交替时先取哪一份的页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: InterleaveParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.interleave",
        tool_version="1.0.0",
        operation="interleave",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    first_path = args["first"]["path"]
    second_path = args["second"]["path"]
    try:
        p1 = profiles[first_path]
        p2 = profiles[second_path]
    except KeyError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, "missing input profile") from exc
    if p1.page_count is None or p2.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    try:
        pages_first = resolve_pages(args["ranges_first"], p1.page_count) if args["ranges_first"] else all_pages(p1.page_count)
        pages_second = resolve_pages(args["ranges_second"], p2.page_count) if args["ranges_second"] else all_pages(p2.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    args["pages_first"] = pages_first
    args["pages_second"] = pages_second
    if not args.get("filename"):
        args["filename"] = f"{Path(first_path).stem}_interleaved.pdf"


def _source_paths(params: InterleaveParams) -> tuple[str, ...]:
    return (params.first.path, params.second.path)


TOOL = ToolDefinition(
    id="pdf.interleave",
    version="1.0.0",
    schema_version=1,
    title="交错混排",
    description="把两份 PDF 的页面按 A1,B1,A2,B2… 交替合并为一个新文件，页数多的一份剩余页追加在末尾。",
    params_model=InterleaveParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/first", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/second", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/ranges_first", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/ranges_second", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/start_with"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"interleave"}), "guaranteed"),
    source_paths=_source_paths,
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-17",),
)
