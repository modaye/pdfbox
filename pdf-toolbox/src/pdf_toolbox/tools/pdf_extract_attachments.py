"""M-10: 提取内嵌附件 → ZIP。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ExtractAttachmentsParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出 ZIP 文件名")


def build_plan(params: ExtractAttachmentsParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.extract_attachments",
        tool_version="1.0.0",
        operation="extract_attachments",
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
        args["filename"] = f"{Path(source).stem}_attachments.zip"


TOOL = ToolDefinition(
    id="pdf.extract_attachments",
    version="1.0.0",
    schema_version=1,
    title="提取内嵌附件",
    description="把 PDF 中内嵌的附件（EmbeddedFiles）全部提取并打包为 ZIP；没有附件时输出空 ZIP。",
    params_model=ExtractAttachmentsParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"extract_attachments"}), "not_applicable"),
    output_kind="archive",
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("C-16",),
)
