"""F-09: 表单扁平化（值固化进页面，不可再编辑）。"""
from __future__ import annotations

from pathlib import Path

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class FlattenFormParams(StrictModel):
    source: InputDocument = Field(description="已填写的 AcroForm PDF")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: FlattenFormParams, ctx: PlanningContext) -> ExecutionPlan:
    plan = ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.flatten_form",
        tool_version="1.0.0",
        operation="flatten_form",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )
    if not plan.normalized_arguments.get("filename"):
        plan.normalized_arguments["filename"] = f"{Path(params.source.path).stem}_flattened.pdf"
    return plan


TOOL = ToolDefinition(
    id="pdf.flatten_form",
    version="1.0.0",
    schema_version=1,
    title="表单扁平化",
    description="将表单当前值的外观固化进页面内容流并移除 Widget 注解与 AcroForm。",
    params_model=FlattenFormParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"flatten_form"}), "best_effort"),
    build_plan=build_plan,
    catalog_refs=("F-09",),
)
