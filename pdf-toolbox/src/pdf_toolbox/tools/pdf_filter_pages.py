"""P-31: 按文本条件筛选页面（关键词/正则，保留或移除命中页）。"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages, resolve_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class FilterPagesParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    keyword: str = Field(min_length=1, description="要匹配的关键词；regex=true 时按正则表达式解释")
    regex: bool = Field(default=False, description="是否把 keyword 当作正则表达式")
    case_sensitive: bool = Field(default=False, description="是否区分大小写")
    mode: Literal["keep", "remove"] = Field(default="keep", description="keep 只保留命中页；remove 移除命中页")
    ranges: str | None = Field(default=None, description="参与筛选的页范围；留空表示全部页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: FilterPagesParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.filter_pages",
        tool_version="1.0.0",
        operation="filter_pages",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    if args["regex"]:
        try:
            re.compile(args["keyword"])
        except re.error as exc:
            raise ToolError(ErrorCode.INVALID_PARAMS, f"invalid regular expression: {exc}") from exc
    try:
        pages = resolve_pages(args["ranges"], profile.page_count) if args["ranges"] else all_pages(profile.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_filtered.pdf"


TOOL = ToolDefinition(
    id="pdf.filter_pages",
    version="1.0.0",
    schema_version=1,
    title="按关键词筛选页面",
    description="按关键词或正则表达式匹配页面文本，保留命中页或移除命中页，可限定页范围。",
    params_model=FilterPagesParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/keyword"},
            {"type": "Control", "scope": "#/properties/regex"},
            {"type": "Control", "scope": "#/properties/case_sensitive"},
            {"type": "Control", "scope": "#/properties/mode"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"filter_pages"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-31",),
)
