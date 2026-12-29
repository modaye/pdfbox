"""Z-08: 压缩预设（邮件/网页/打印/归档一键应用）。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan

# preset -> (mode, dpi, quality, label)
PRESETS: dict[str, tuple[str, int | None, int | None, str]] = {
    "web": ("lossy", 96, 55, "网页：低分辨率 JPEG，体积最小"),
    "email": ("lossy", 150, 65, "邮件：均衡分辨率与体积"),
    "print": ("lossless", None, None, "打印：无损优化，保留文字与矢量"),
    "archive": ("lossless", None, None, "归档：无损优化，保留文字与矢量"),
}


class CompressPresetParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    preset: Literal["web", "email", "print", "archive"] = Field(
        default="email",
        description="预设：web(96dpi/JPEG55) / email(150dpi/JPEG65) 为有损栅格化；print / archive 为无损优化",
    )
    grayscale: bool = Field(default=False, description="仅对 web/email 生效：转灰度进一步减小体积")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: CompressPresetParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.compress_preset",
        tool_version="1.0.0",
        operation="compress_preset",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    mode, dpi, quality, _label = PRESETS[args["preset"]]
    args.update({"pages": all_pages(profile.page_count), "mode": mode, "dpi": dpi, "quality": quality})
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_{args['preset']}.pdf"


TOOL = ToolDefinition(
    id="pdf.compress_preset",
    version="1.0.0",
    schema_version=1,
    title="压缩预设",
    description=(
        "一键压缩：web/email 按预设 DPI 栅格化为 JPEG（文字不可选）；print/archive 为无损优化（保留文字与矢量）。"
        "结果包含压缩前后体积与压缩比。"
    ),
    params_model=CompressPresetParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/preset"},
            {"type": "Control", "scope": "#/properties/grayscale"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"compress_preset"}), "best_effort"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("Z-08",),
)
