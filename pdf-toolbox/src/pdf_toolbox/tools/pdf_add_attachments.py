"""M-10: 向 PDF 添加内嵌附件。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class AddAttachmentsParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    files: list[str] = Field(min_length=1, description="要附加的文件路径列表")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: AddAttachmentsParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.add_attachments",
        tool_version="1.0.0",
        operation="add_attachments",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    for file_path in args["files"]:
        candidate = Path(file_path)
        if not candidate.is_file():
            raise ToolError(ErrorCode.INPUT_NOT_FOUND, f"attachment file not found: {candidate.name}")
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_attached.pdf"


TOOL = ToolDefinition(
    id="pdf.add_attachments",
    version="1.0.0",
    schema_version=1,
    title="添加内嵌附件",
    description="把本地文件作为内嵌附件（EmbeddedFiles）添加到 PDF 中，保留原文档内容与已有附件。",
    params_model=AddAttachmentsParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/files", "options": {"widget": "file-list-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"add_attachments"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("M-10",),
)
