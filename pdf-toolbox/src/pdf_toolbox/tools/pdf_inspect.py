"""M-01: 查看文档信息（只读、无写入）。"""
from __future__ import annotations

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import InputDocument, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class InspectParams(StrictModel):
    source: InputDocument = Field(description="待检查的 PDF 文件")
    include_page_geometry: bool = Field(default=True, description="包含每页尺寸（pt）")


def build_plan(params: InspectParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.inspect",
        tool_version="1.0.0",
        operation="inspect",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


TOOL = ToolDefinition(
    id="pdf.inspect",
    version="1.0.0",
    schema_version=1,
    title="查看文档信息",
    description="读取 PDF 版本、页数、元数据、页面尺寸与书签数量，只读不写文件。",
    params_model=InspectParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/include_page_geometry"},
        ],
    },
    policy=ToolPolicy(
        risk_level="low",
        writes_files=False,
        may_overwrite=False,
        requires_confirmation=False,
        network_access="none",
    ),
    requirements=ToolRequirements(operations=frozenset({"inspect"}), preservation_policy="strict"),
    build_plan=build_plan,
    catalog_refs=("M-01",),
)
