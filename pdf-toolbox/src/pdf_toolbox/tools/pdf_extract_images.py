"""C-15: 提取全部内嵌图片 → ZIP（去重、按页命名、尽量原格式导出）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ExtractImagesParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    dedupe: bool = Field(default=True, description="相同图片只导出一份")
    min_pixels: int = Field(default=0, ge=0, description="忽略像素总数（宽×高）小于该值的图片，如 10000；0 表示全部")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出 ZIP 文件名")


def build_plan(params: ExtractImagesParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.extract_images",
        tool_version="1.0.0",
        operation="extract_images",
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
        args["filename"] = f"{Path(source).stem}_images.zip"


TOOL = ToolDefinition(
    id="pdf.extract_images",
    version="1.0.0",
    schema_version=1,
    title="提取内嵌图片",
    description=(
        "提取 PDF 中全部内嵌图片并打包为 ZIP：JPEG/JP2 原样导出，其余（Flate 等）转为 PNG；"
        "按页命名（page001_img01.png），可选去重与最小尺寸过滤。"
    ),
    params_model=ExtractImagesParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/dedupe"},
            {"type": "Control", "scope": "#/properties/min_pixels"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"extract_images"}), "not_applicable"),
    output_kind="archive",
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("C-15",),
)
