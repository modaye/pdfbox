"""P-26: 替换页面（用另一 PDF 的页替换目标页）。"""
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


class ReplacePagesParams(StrictModel):
    source: InputDocument = Field(description="目标 PDF（被替换的文档）")
    replacement: InputDocument = Field(description="来源 PDF（提供替换页的文档）")
    ranges: str = Field(min_length=1, description="要替换的目标页范围，如 2-3 或 1,3")
    replacement_ranges: str | None = Field(
        default=None, description="来源页范围；留空按顺序取来源 PDF 的前 N 页（N 为目标页数）"
    )
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: ReplacePagesParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.replace_pages",
        tool_version="1.0.0",
        operation="replace_pages",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def _source_paths(params: ReplacePagesParams) -> tuple[str, ...]:
    return (params.source.path, params.replacement.path)


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    replacement = args["replacement"]["path"]
    src_profile = profiles[source]
    rep_profile = profiles[replacement]
    if src_profile.page_count is None or rep_profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    try:
        targets = resolve_pages(args["ranges"], src_profile.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    if args.get("replacement_ranges"):
        try:
            sources = resolve_pages(args["replacement_ranges"], rep_profile.page_count)
        except ToolError as exc:
            raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    else:
        if len(targets) > rep_profile.page_count:
            raise ToolError(
                ErrorCode.INVALID_PARAMS,
                f"replacement PDF has {rep_profile.page_count} pages, fewer than the {len(targets)} target pages",
            )
        sources = list(range(1, len(targets) + 1))
    if len(sources) != len(targets):
        raise ToolError(
            ErrorCode.INVALID_PARAMS,
            f"replacement page count ({len(sources)}) must match target page count ({len(targets)})",
        )
    args["pages"] = targets
    args["replacement_pages"] = sources
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_replaced.pdf"


TOOL = ToolDefinition(
    id="pdf.replace_pages",
    version="1.0.0",
    schema_version=1,
    title="替换页面",
    description="用另一份 PDF 的指定页面替换当前 PDF 的指定页，页数与顺序一一对应，其余页面保持不变。",
    params_model=ReplacePagesParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/replacement", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/replacement_ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"replace_pages"}), "balanced"),
    source_paths=_source_paths,
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-26",),
)
