"""C-08: PDF → JPG / PNG / WebP（逐页导出，DPI 可调）。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages, resolve_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ToImagesParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    format: Literal["png", "jpg", "webp"] = Field(default="png", description="输出图片格式")
    dpi: int = Field(default=150, ge=36, le=600, description="渲染分辨率（DPI）")
    quality: int = Field(default=90, ge=1, le=100, description="JPG/WebP 质量（1-100）")
    ranges: str | None = Field(default=None, description="要导出的页范围；留空表示全部页")
    filename_prefix: str | None = Field(default=None, description="输出文件名前缀；默认使用源文件名")
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: ToImagesParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.to_images",
        tool_version="1.0.0",
        operation="to_images",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    try:
        pages = resolve_pages(args["ranges"], profile.page_count) if args["ranges"] else all_pages(profile.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    args["pages"] = pages
    if not args.get("filename_prefix"):
        args["filename_prefix"] = Path(source).stem


TOOL = ToolDefinition(
    id="pdf.to_images",
    version="1.0.0",
    schema_version=1,
    title="PDF 转图片",
    description="把 PDF 每一页渲染为 PNG/JPG/WebP 图片，DPI 可调，可只导出选中页。",
    params_model=ToImagesParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/format"},
            {"type": "Control", "scope": "#/properties/dpi"},
            {"type": "Control", "scope": "#/properties/quality"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/filename_prefix"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"to_images"}), "not_applicable"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    output_kind="images",
    catalog_refs=("C-08",),
)
