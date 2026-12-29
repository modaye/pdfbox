"""P-15: 按奇偶页拆分（分离单面/双面扫描件）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class SplitOddEvenParams(StrictModel):
    source: InputDocument = Field(description="待拆分的 PDF 文件")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    name_template: str = Field(
        default="{stem}_{kind}.pdf",
        description="输出命名模板，{kind} 为 odd 或 even",
    )


def build_plan(params: SplitOddEvenParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.split_odd_even",
        tool_version="1.0.0",
        operation="split_odd_even",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    profile = profiles[args["source"]["path"]]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    pages = all_pages(profile.page_count)
    args["odd_pages"] = [p for p in pages if p % 2 == 1]
    args["even_pages"] = [p for p in pages if p % 2 == 0]


TOOL = ToolDefinition(
    id="pdf.split_odd_even",
    version="1.0.0",
    schema_version=1,
    title="按奇偶页拆分",
    description="把奇数页与偶数页分别输出为两个 PDF，适用于双面扫描件分离。",
    params_model=SplitOddEvenParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/name_template"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"split_odd_even"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-15",),
)
