"""Q-01: 打开前 PDF 语法/结构校验。"""
from __future__ import annotations

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import InputDocument, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ValidateParams(StrictModel):
    source: InputDocument = Field(description="待校验的 PDF 文件")


def build_plan(params: ValidateParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.validate_structure",
        tool_version="1.0.0",
        operation="validate_structure",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


TOOL = ToolDefinition(
    id="pdf.validate_structure",
    version="1.0.0",
    schema_version=1,
    title="PDF 结构校验",
    description="只读检查严格语法、xref、trailer 与页面树，输出结构化校验报告。",
    params_model=ValidateParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
        ],
    },
    policy=ToolPolicy("low", False, False, False, "none"),
    requirements=ToolRequirements(frozenset({"validate_structure"}), "strict"),
    build_plan=build_plan,
    tolerates_parse_failure=True,
    catalog_refs=("Q-01",),
)
