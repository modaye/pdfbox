"""P-09: 复制/重复页面。"""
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


class DuplicateParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    ranges: str = Field(description="要复制的页范围，如 1,3-4")
    times: int = Field(default=1, ge=1, le=20, description="每页重复的额外份数")
    position: int | None = Field(default=None, ge=0, description="副本插入位置；留空表示追加到末尾")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: DuplicateParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.duplicate_pages",
        tool_version="1.0.0",
        operation="select_pages",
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
        selected = resolve_pages(args["ranges"], profile.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    original = all_pages(profile.page_count)
    copies = selected * args["times"]
    position = args.get("position")
    if position is None:
        pages = original + copies
    else:
        if position > profile.page_count:
            raise ToolError(ErrorCode.INVALID_PARAMS, "position exceeds page count")
        pages = original[:position] + copies + original[position:]
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_duplicated.pdf"


TOOL = ToolDefinition(
    id="pdf.duplicate_pages",
    version="1.0.0",
    schema_version=1,
    title="复制/重复页面",
    description="将指定页复制若干份并追加到文档末尾，输出新文件。",
    params_model=DuplicateParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/times"},
            {"type": "Control", "scope": "#/properties/position"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"select_pages"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-09",),
)
