"""S-07 / S-20 / M-16: 清理去痕（元数据/XMP/缩略图/脚本/附件/链接）。"""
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


class SanitizeParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    remove_metadata: bool = Field(default=True, description="清除文档信息字典（Title/Author/Subject 等）")
    remove_xmp: bool = Field(default=True, description="清除 XMP 元数据流")
    remove_thumbnails: bool = Field(default=True, description="清除页面缩略图（/Thumb）")
    remove_scripts: bool = Field(default=True, description="清除 JavaScript、打开动作（OpenAction）、附加动作（AA）与 XFA")
    remove_attachments: bool = Field(default=True, description="清除内嵌附件（EmbeddedFiles 与 /AF 关联文件）")
    remove_links: bool = Field(default=False, description="移除全部链接注释（含外部 URI 链接）")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: SanitizeParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.sanitize",
        tool_version="1.0.0",
        operation="sanitize",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    args["pages"] = all_pages(profile.page_count)
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_sanitized.pdf"


TOOL = ToolDefinition(
    id="pdf.sanitize",
    version="1.0.0",
    schema_version=1,
    title="清理去痕",
    description=(
        "对外发送前清理文档痕迹：移除文档信息、XMP、缩略图、JavaScript/打开动作、内嵌附件，可选移除全部链接注释；"
        "页面内容保持不变。"
    ),
    params_model=SanitizeParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/remove_metadata"},
            {"type": "Control", "scope": "#/properties/remove_xmp"},
            {"type": "Control", "scope": "#/properties/remove_thumbnails"},
            {"type": "Control", "scope": "#/properties/remove_scripts"},
            {"type": "Control", "scope": "#/properties/remove_attachments"},
            {"type": "Control", "scope": "#/properties/remove_links"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"sanitize"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("S-07", "S-20", "M-16"),
)
