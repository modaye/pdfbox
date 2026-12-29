"""C-09: PDF → 多页 TIFF / BMP（扫描归档与传真交换）。"""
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


class ToTiffParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    format: Literal["tiff", "bmp"] = Field(default="tiff", description="输出图片格式")
    dpi: int = Field(default=200, ge=36, le=600, description="渲染分辨率（DPI）")
    grayscale: bool = Field(default=False, description="灰度输出")
    multi_page: bool = Field(default=True, description="TIFF 合并为单个多页文件（BMP 固定逐页输出）")
    compression: Literal["none", "deflate"] = Field(default="none", description="TIFF 压缩方式")
    ranges: str | None = Field(default=None, description="要导出的页范围；留空表示全部页")
    filename: str | None = Field(default=None, description="合并 TIFF 的文件名；逐页导出时使用前缀")
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: ToTiffParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.to_tiff",
        tool_version="1.0.0",
        operation="to_tiff",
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
    stem = Path(source).stem
    if not args.get("filename"):
        args["filename"] = f"{stem}.{args['format']}"


TOOL = ToolDefinition(
    id="pdf.to_tiff",
    version="1.0.0",
    schema_version=1,
    title="PDF 转多页 TIFF / BMP",
    description="将 PDF 逐页渲染为多页 TIFF（支持灰度与 Deflate 压缩）或逐页 BMP，常用于扫描件归档与传真交换。",
    params_model=ToTiffParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/format"},
            {"type": "Control", "scope": "#/properties/dpi"},
            {"type": "Control", "scope": "#/properties/grayscale"},
            {"type": "Control", "scope": "#/properties/multi_page"},
            {"type": "Control", "scope": "#/properties/compression"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/filename"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"to_tiff"}), "not_applicable"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    output_kind="images",
    catalog_refs=("C-09",),
)
