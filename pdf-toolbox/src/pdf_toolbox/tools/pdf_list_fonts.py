"""M-04: 字体清单与嵌入状态检查（输出 JSON 报告）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ListFontsParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出 JSON 文件名")


def build_plan(params: ListFontsParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.list_fonts",
        tool_version="1.0.0",
        operation="list_fonts",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_fonts.json"


TOOL = ToolDefinition(
    id="pdf.list_fonts",
    version="1.0.0",
    schema_version=1,
    title="字体清单与嵌入状态",
    description="列出文档使用的全部字体（名称、类型、使用页码）并标注是否已嵌入，输出 JSON 报告；只读不修改文件。",
    params_model=ListFontsParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"list_fonts"}), "not_applicable"),
    output_kind="text",
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("M-04",),
)
