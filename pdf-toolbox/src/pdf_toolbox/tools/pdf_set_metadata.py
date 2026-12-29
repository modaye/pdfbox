"""M-02: 编辑文档信息（Info 字典读写；清空时可同时移除 XMP 元数据流）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class SetMetadataParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    title: str | None = Field(default=None, description="标题；留空表示不修改，空字符串表示清除")
    author: str | None = Field(default=None, description="作者")
    subject: str | None = Field(default=None, description="主题")
    keywords: str | None = Field(default=None, description="关键词")
    creator: str | None = Field(default=None, description="创建程序")
    producer: str | None = Field(default=None, description="生成器")
    clear_existing: bool = Field(default=False, description="先清空全部已有元数据（含 XMP）")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: SetMetadataParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.set_metadata",
        tool_version="1.0.0",
        operation="set_metadata",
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
        args["filename"] = f"{Path(source).stem}_metadata.pdf"


TOOL = ToolDefinition(
    id="pdf.set_metadata",
    version="1.0.0",
    schema_version=1,
    title="编辑文档信息",
    description="修改标题、作者、主题、关键词等文档信息（Info 字典）；可一键清空全部元数据并移除 XMP。",
    params_model=SetMetadataParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/title"},
            {"type": "Control", "scope": "#/properties/author"},
            {"type": "Control", "scope": "#/properties/subject"},
            {"type": "Control", "scope": "#/properties/keywords"},
            {"type": "Control", "scope": "#/properties/creator"},
            {"type": "Control", "scope": "#/properties/producer"},
            {"type": "Control", "scope": "#/properties/clear_existing"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"set_metadata"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("M-02",),
)
