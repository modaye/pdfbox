"""E-01: 添加文字（文本框、字体/字号/颜色/对齐，支持中文与自动换行）。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class AddTextParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    text: str = Field(min_length=1, description="要添加的文字，支持多行（换行符分段）")
    page: int = Field(default=1, ge=1, description="目标页码（从 1 开始）")
    all_pages: bool = Field(default=False, description="应用到全部页面（忽略 page）")
    x_mm: float = Field(default=20.0, ge=0, le=2000, description="文本框左边缘距页面左边缘（毫米）")
    y_mm: float = Field(default=20.0, ge=0, le=2000, description="文本框上边缘距页面上边缘（毫米）")
    box_width_mm: float | None = Field(
        default=None, gt=0, le=2000, description="文本框宽度（毫米）；留空为单行不换行，填写后自动换行"
    )
    font_size: int = Field(default=14, ge=4, le=200, description="字号（磅）")
    bold: bool = Field(default=False, description="是否加粗")
    color: str = Field(default="#000000", pattern=r"^#[0-9a-fA-F]{6}$", description="文字颜色（#RRGGBB）")
    align: Literal["left", "center", "right"] = Field(default="left", description="文本对齐方式")
    opacity: float = Field(default=1.0, ge=0.05, le=1.0, description="不透明度（0.05-1.0）")
    rotation: int = Field(default=0, ge=-180, le=180, description="绕文本框左上角的旋转角度（度，顺时针）")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: AddTextParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.add_text",
        tool_version="1.0.0",
        operation="add_text",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    if not args["text"].strip():
        raise ToolError(ErrorCode.INVALID_PARAMS, "text must not be blank")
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
        args["filename"] = f"{Path(source).stem}_text.pdf"


TOOL = ToolDefinition(
    id="pdf.add_text",
    version="1.0.0",
    schema_version=1,
    title="添加文字",
    description="在指定页或全部页面的任意位置添加文字，支持中文、字号/颜色/加粗、对齐、自动换行与旋转。",
    params_model=AddTextParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/text"},
            {"type": "Control", "scope": "#/properties/page"},
            {"type": "Control", "scope": "#/properties/all_pages"},
            {"type": "Control", "scope": "#/properties/x_mm"},
            {"type": "Control", "scope": "#/properties/y_mm"},
            {"type": "Control", "scope": "#/properties/box_width_mm"},
            {"type": "Control", "scope": "#/properties/font_size"},
            {"type": "Control", "scope": "#/properties/bold"},
            {"type": "Control", "scope": "#/properties/color"},
            {"type": "Control", "scope": "#/properties/align"},
            {"type": "Control", "scope": "#/properties/opacity"},
            {"type": "Control", "scope": "#/properties/rotation"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"add_text"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("E-01",),
)
