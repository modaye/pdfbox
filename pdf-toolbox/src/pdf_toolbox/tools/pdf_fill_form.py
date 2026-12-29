"""F-01 / F-02: 填写 AcroForm 文本域、复选框、单选与下拉域。"""
from __future__ import annotations

from pathlib import Path

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class FillFormParams(StrictModel):
    source: InputDocument = Field(description="带 AcroForm 的 PDF")
    values: dict[str, str] = Field(min_length=1, description="字段名到值的映射；复选框用 /Yes 或 /Off")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: FillFormParams, ctx: PlanningContext) -> ExecutionPlan:
    plan = ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.fill_form",
        tool_version="1.0.0",
        operation="fill_form",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )
    if not plan.normalized_arguments.get("filename"):
        plan.normalized_arguments["filename"] = f"{Path(params.source.path).stem}_filled.pdf"
    return plan


TOOL = ToolDefinition(
    id="pdf.fill_form",
    version="1.0.0",
    schema_version=1,
    title="填写表单字段",
    description="按字段名填写 AcroForm 文本、复选框、单选与下拉域，输出新文件。",
    params_model=FillFormParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/values"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"fill_form"}), "best_effort"),
    build_plan=build_plan,
    catalog_refs=("F-01", "F-02"),
)
