"""E-02: 添加图片（PNG/JPG/WebP，位置、尺寸、旋转、透明度，保持比例）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class AddImageParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    image_path: str = Field(min_length=1, description="图片文件路径（PNG/JPG/WebP/BMP）")
    page: int = Field(default=1, ge=1, description="目标页码（从 1 开始）")
    all_pages: bool = Field(default=False, description="应用到全部页面（忽略 page）")
    x_mm: float = Field(default=20.0, ge=0, le=2000, description="图片左上角距页面左边缘（毫米）")
    y_mm: float = Field(default=20.0, ge=0, le=2000, description="图片左上角距页面上边缘（毫米）")
    width_mm: float | None = Field(default=None, gt=0, le=2000, description="目标宽度（毫米）；留空按原图或高度推算")
    height_mm: float | None = Field(default=None, gt=0, le=2000, description="目标高度（毫米）；留空按原图或宽度推算")
    keep_aspect: bool = Field(default=True, description="保持宽高比（同时指定宽高时等比缩放到框内）")
    rotation: int = Field(default=0, ge=-180, le=180, description="绕图片中心旋转的角度（度，顺时针）")
    opacity: float = Field(default=1.0, ge=0.05, le=1.0, description="不透明度（0.05-1.0）")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: AddImageParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.add_image",
        tool_version="1.0.0",
        operation="add_image",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    image = Path(args["image_path"])
    if not image.is_file():
        raise ToolError(ErrorCode.INPUT_NOT_FOUND, f"image not found: {image.name}")
    if args["all_pages"]:
        args["pages"] = list(range(1, profile.page_count + 1))
    else:
        if args["page"] > profile.page_count:
            raise ToolError(
                ErrorCode.INVALID_PARAMS,
                f"page {args['page']} out of range (1-{profile.page_count})",
            )
        args["pages"] = [args["page"]]
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_image.pdf"


TOOL = ToolDefinition(
    id="pdf.add_image",
    version="1.0.0",
    schema_version=1,
    title="添加图片",
    description="在指定页或全部页面的任意位置叠加图片（PNG/JPG/WebP），支持毫米定位、尺寸约束、旋转与透明度。",
    params_model=AddImageParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/image_path", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/page"},
            {"type": "Control", "scope": "#/properties/all_pages"},
            {"type": "Control", "scope": "#/properties/x_mm"},
            {"type": "Control", "scope": "#/properties/y_mm"},
            {"type": "Control", "scope": "#/properties/width_mm"},
            {"type": "Control", "scope": "#/properties/height_mm"},
            {"type": "Control", "scope": "#/properties/keep_aspect"},
            {"type": "Control", "scope": "#/properties/rotation"},
            {"type": "Control", "scope": "#/properties/opacity"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"add_image"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("E-02",),
)
