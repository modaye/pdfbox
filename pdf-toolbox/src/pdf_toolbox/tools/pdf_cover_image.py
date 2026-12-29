"""M-17: 文档封面与缩略图预览生成（用于文件列表展示）。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class CoverImageParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    page: int = Field(default=1, ge=1, description="用于生成预览的页码")
    width_px: int = Field(default=400, ge=64, le=2000, description="缩略图宽度（像素），高度等比")
    dpi: int = Field(default=150, ge=36, le=600, description="渲染分辨率（DPI）")
    format: Literal["png", "jpg"] = Field(default="png", description="输出图片格式")
    quality: int = Field(default=90, ge=1, le=100, description="JPG 质量")
    grayscale: bool = Field(default=False, description="灰度输出")
    filename: str | None = Field(default=None, description="输出文件名")
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: CoverImageParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.cover_image",
        tool_version="1.0.0",
        operation="cover_image",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    if args["page"] > profile.page_count:
        raise ToolError(ErrorCode.INVALID_PARAMS, f"page {args['page']} exceeds page count {profile.page_count}")
    if not args.get("filename"):
        suffix = "" if args["page"] == 1 else f"_p{args['page']:03d}"
        args["filename"] = f"{Path(source).stem}_cover{suffix}.{args['format']}"


TOOL = ToolDefinition(
    id="pdf.cover_image",
    version="1.0.0",
    schema_version=1,
    title="生成封面/缩略图预览",
    description="把指定页（默认首页）渲染为固定宽度、等比缩放的 PNG/JPG 封面缩略图，用于文件列表与封面预览。",
    params_model=CoverImageParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/page"},
            {"type": "Control", "scope": "#/properties/width_px"},
            {"type": "Control", "scope": "#/properties/dpi"},
            {"type": "Control", "scope": "#/properties/format"},
            {"type": "Control", "scope": "#/properties/quality"},
            {"type": "Control", "scope": "#/properties/grayscale"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"cover_image"}), "not_applicable"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    output_kind="images",
    catalog_refs=("M-17",),
)
