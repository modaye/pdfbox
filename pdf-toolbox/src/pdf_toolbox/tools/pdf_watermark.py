"""E-04 / S-05: 添加水印（文字或图片、透明度、旋转、平铺、前景/背景、全部/奇偶页）。"""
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


class WatermarkParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    kind: Literal["text", "image"] = Field(default="text", description="水印类型：文字或图片")
    text: str | None = Field(default=None, description="水印文字（文字水印必填）")
    image_path: str | None = Field(default=None, description="水印图片路径（图片水印必填，PNG/JPG）")
    opacity: float = Field(default=0.15, ge=0.01, le=1.0, description="不透明度（0.01-1.0）")
    rotation: int = Field(default=45, ge=-180, le=180, description="旋转角度（度，顺时针）")
    font_size: int = Field(default=48, ge=6, le=200, description="文字水印字号（磅）")
    color: str = Field(default="#808080", pattern=r"^#[0-9a-fA-F]{6}$", description="文字颜色（#RRGGBB）")
    tile: bool = Field(default=True, description="平铺；false 时单个居中")
    image_scale: float = Field(default=0.3, ge=0.02, le=1.0, description="图片水印宽度占页宽比例")
    behind: bool = Field(default=False, description="置于内容下方（背景）；false 为内容上方（前景）")
    pages_mode: Literal["all", "odd", "even"] = Field(default="all", description="应用页：全部/奇数页/偶数页")
    ranges: str | None = Field(default=None, description="限定页范围；留空表示全部")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: WatermarkParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.watermark",
        tool_version="1.0.0",
        operation="watermark",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    if args["kind"] == "text" and not (args.get("text") or "").strip():
        raise ToolError(ErrorCode.INVALID_PARAMS, "text watermark requires non-empty text")
    if args["kind"] == "image" and not (args.get("image_path") or "").strip():
        raise ToolError(ErrorCode.INVALID_PARAMS, "image watermark requires image_path")
    try:
        pages = resolve_pages(args["ranges"], profile.page_count) if args["ranges"] else all_pages(profile.page_count)
    except ToolError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, exc.safe_message) from exc
    if args["pages_mode"] == "odd":
        pages = [p for p in pages if p % 2 == 1]
    elif args["pages_mode"] == "even":
        pages = [p for p in pages if p % 2 == 0]
    if not pages:
        raise ToolError(ErrorCode.INVALID_PARAMS, "no pages selected for watermark")
    args["pages"] = pages
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_watermarked.pdf"


TOOL = ToolDefinition(
    id="pdf.watermark",
    version="1.0.0",
    schema_version=1,
    title="添加水印",
    description="为全部、奇数或偶数页添加文字/图片水印，支持透明度、旋转、平铺与前景/背景切换。",
    params_model=WatermarkParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/kind"},
            {"type": "Control", "scope": "#/properties/text"},
            {"type": "Control", "scope": "#/properties/image_path", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/opacity"},
            {"type": "Control", "scope": "#/properties/rotation"},
            {"type": "Control", "scope": "#/properties/font_size"},
            {"type": "Control", "scope": "#/properties/color"},
            {"type": "Control", "scope": "#/properties/tile"},
            {"type": "Control", "scope": "#/properties/image_scale"},
            {"type": "Control", "scope": "#/properties/behind"},
            {"type": "Control", "scope": "#/properties/pages_mode"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"watermark"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("E-04", "S-05"),
)
