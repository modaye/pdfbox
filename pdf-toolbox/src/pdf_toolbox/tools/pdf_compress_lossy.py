"""Z-01: 有损压缩（按 DPI 栅格化页面并以 JPEG 重新封装）。"""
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


class CompressLossyParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    dpi: int = Field(default=150, ge=36, le=600, description="栅格化分辨率（DPI），常用档位 72 / 150 / 300")
    quality: int = Field(default=75, ge=1, le=100, description="JPEG 质量（1-100，越低体积越小）")
    grayscale: bool = Field(default=False, description="转为灰度图以进一步减小体积")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: CompressLossyParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.compress_lossy",
        tool_version="1.0.0",
        operation="compress_lossy",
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
        args["filename"] = f"{Path(source).stem}_compressed.pdf"


TOOL = ToolDefinition(
    id="pdf.compress_lossy",
    version="1.0.0",
    schema_version=1,
    title="有损压缩 PDF",
    description=(
        "将每页按指定 DPI 栅格化为 JPEG 后重新封装，显著减小扫描件/图片型 PDF 的体积；"
        "注意：压缩后文字不可再选中或搜索。"
    ),
    params_model=CompressLossyParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/dpi"},
            {"type": "Control", "scope": "#/properties/quality"},
            {"type": "Control", "scope": "#/properties/grayscale"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"compress_lossy"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("Z-01",),
)
