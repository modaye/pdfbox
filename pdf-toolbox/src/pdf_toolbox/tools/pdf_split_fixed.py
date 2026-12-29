"""P-14: 按固定页数拆分（每 N 页生成一个 PDF）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class SplitFixedParams(StrictModel):
    source: InputDocument = Field(description="待拆分的 PDF 文件")
    pages_per_file: int = Field(default=10, ge=1, le=5000, description="每个输出文件的页数")
    name_template: str = Field(
        default="{stem}_part{index}_{start}-{end}.pdf",
        description="输出命名模板，支持 {stem} {index} {start} {end}",
    )
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: SplitFixedParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.split_fixed",
        tool_version="1.0.0",
        operation="split_fixed",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    profile = profiles[args["source"]["path"]]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    size = args["pages_per_file"]
    chunks = []
    index = 1
    for start in range(1, profile.page_count + 1, size):
        end = min(start + size - 1, profile.page_count)
        chunks.append({"index": index, "start": start, "end": end})
        index += 1
    args["chunks"] = chunks


TOOL = ToolDefinition(
    id="pdf.split_fixed",
    version="1.0.0",
    schema_version=1,
    title="按固定页数拆分",
    description="每 N 页拆分为一个新 PDF，文件名包含分段序号与页码范围。",
    params_model=SplitFixedParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/pages_per_file"},
            {"type": "Control", "scope": "#/properties/name_template"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"split_fixed"}), "balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-14",),
)
