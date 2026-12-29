"""P-06: 重排页面（按指定页序输出新 PDF，后端引擎）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import parse_page_order
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ReorderParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    order: str = Field(description="新的页面顺序，如 3,1,2,4-6（可重复，1-based 含端点）")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: ReorderParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.reorder",
        tool_version="1.0.0",
        operation="reorder_pages",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    args["pages"] = parse_page_order(args["order"], profile.page_count)
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_reordered.pdf"


TOOL = ToolDefinition(
    id="pdf.reorder",
    version="1.0.0",
    schema_version=1,
    title="重排页面",
    description="按指定页序（如 3,1,2,4-6）生成新 PDF，可重复页、可只保留部分页。",
    params_model=ReorderParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/order", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"reorder_pages"}), "guaranteed"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-06",),
)
