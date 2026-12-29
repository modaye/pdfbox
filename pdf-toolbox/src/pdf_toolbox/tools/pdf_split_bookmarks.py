"""P-12: 按书签层级拆分（每个书签起始页到下一个同级书签前为一章）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class SplitBookmarksParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    level: int = Field(default=1, ge=1, le=6, description="按第几级书签拆分（1 为顶层）")
    name_template: str = Field(
        default="{stem}_{index:02d}_{title}.pdf",
        description="输出命名模板，支持 {stem} {index} {title} {start} {end}",
    )
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: SplitBookmarksParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.split_bookmarks",
        tool_version="1.0.0",
        operation="split_bookmarks",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    profile = profiles[args["source"]["path"]]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")


TOOL = ToolDefinition(
    id="pdf.split_bookmarks",
    version="1.0.0",
    schema_version=1,
    title="按书签拆分",
    description="按指定层级的书签把文档拆分为多个 PDF，文件名带书签标题与页码范围。",
    params_model=SplitBookmarksParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/level"},
            {"type": "Control", "scope": "#/properties/name_template"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"split_bookmarks"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-12",),
)
