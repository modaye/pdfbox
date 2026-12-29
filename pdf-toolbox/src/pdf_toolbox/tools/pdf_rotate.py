"""P-07: 旋转页面（90/180/270，单页或全部）。"""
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


class RotateParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    angle: Literal[90, 180, 270, -90, -180, -270] = Field(description="旋转角度（度，顺时针）")
    ranges: str | None = Field(default=None, description="要旋转的页范围；留空表示全部页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: RotateParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.rotate",
        tool_version="1.0.0",
        operation="rotate_pages",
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
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_rotated.pdf"


TOOL = ToolDefinition(
    id="pdf.rotate",
    version="1.0.0",
    schema_version=1,
    title="旋转页面",
    description="通过无损 /Rotate 属性旋转单页或全部页面，不重编码页面内容。",
    params_model=RotateParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/angle"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"rotate_pages"}), "guaranteed"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-07",),
)
