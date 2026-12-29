"""I-04: 图片 (JPG/PNG/WebP/BMP) → PDF（多图合并、页大小、方向、边距、适配方式）。"""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class FromImagesParams(StrictModel):
    images: list[str] = Field(min_length=1, description="图片文件路径列表（JPG/PNG/WebP/BMP），按顺序生成页面")
    page_size: Literal["auto", "a4", "a3", "a5", "letter"] = Field(
        default="a4", description="页面尺寸；auto 按第一张图片尺寸建页"
    )
    orientation: Literal["auto", "portrait", "landscape"] = Field(default="auto", description="页面方向")
    fit: Literal["contain", "cover", "stretch"] = Field(
        default="contain", description="图片适配：等比放入、裁剪铺满或拉伸"
    )
    margin_mm: float = Field(default=10.0, ge=0, le=50, description="页边距（毫米）")
    background: Literal["white", "black"] = Field(default="white", description="页面背景色")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出 PDF 文件名")


def build_plan(params: FromImagesParams, ctx: PlanningContext) -> ExecutionPlan:
    plan = ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.from_images",
        tool_version="1.0.0",
        operation="from_images",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )
    if not plan.normalized_arguments.get("filename"):
        plan.normalized_arguments["filename"] = "images.pdf"
    return plan


def _source_paths(params: FromImagesParams) -> tuple[str, ...]:
    return tuple(params.images)


TOOL = ToolDefinition(
    id="pdf.from_images",
    version="1.0.0",
    schema_version=1,
    title="图片转 PDF",
    description="把多张图片按顺序合并为一个 PDF，多页 TIFF 逐帧展开为多页；支持 A4/A3/A5/Letter/自动页面、边距与适配方式。",
    params_model=FromImagesParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/images", "options": {"widget": "file-list-picker"}},
            {"type": "Control", "scope": "#/properties/page_size"},
            {"type": "Control", "scope": "#/properties/orientation"},
            {"type": "Control", "scope": "#/properties/fit"},
            {"type": "Control", "scope": "#/properties/margin_mm"},
            {"type": "Control", "scope": "#/properties/background"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"from_images"}), "not_applicable"),
    source_paths=_source_paths,
    build_plan=build_plan,
    tolerates_parse_failure=True,
    catalog_refs=("I-04", "I-05"),
)
