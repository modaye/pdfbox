"""P-02: 按页码/范围拆分（多输出 + 条件表单 + 文件事务）。"""
from __future__ import annotations

from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel, parse_page_ranges
from pdf_toolbox.engines.contracts import ExecutionPlan


class SplitParams(StrictModel):
    source: InputDocument = Field(description="待拆分的 PDF 文件")
    ranges: str = Field(description="页码范围，如 1-3,5,8-10（1-based，含端点）")
    name_template: str = Field(
        default="{stem}_part{index}_{start}-{end}.pdf",
        description="输出命名模板，支持 {stem} {index} {start} {end}",
    )
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: SplitParams, ctx: PlanningContext) -> ExecutionPlan:
    # Page-range validation happens at planning time via probe results in the
    # invoker; here we keep a normalized representation for the engine adapter.
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.split",
        tool_version="1.0.0",
        operation="split_pages",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    """Validate ranges against the probed page count before any engine writes."""
    profile = profiles[plan.normalized_arguments["source"]["path"]]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "cannot split a document with unknown page count")
    try:
        ranges = parse_page_ranges(plan.normalized_arguments["ranges"], profile.page_count)
    except ValueError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, str(exc)) from exc
    plan.normalized_arguments["ranges_parsed"] = [r.model_dump() for r in ranges]


TOOL = ToolDefinition(
    id="pdf.split",
    version="1.0.0",
    schema_version=1,
    title="按页码/范围拆分",
    description="按 1-based 含端点页码范围拆分为多个 PDF，输出到新文件，默认不覆盖。",
    params_model=SplitParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {
                "type": "Control",
                "scope": "#/properties/name_template",
                "rule": {
                    "effect": "SHOW",
                    "condition": {"scope": "#/properties/name_template", "schema": {"minLength": 1}},
                },
            },
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy(
        risk_level="medium",
        writes_files=True,
        may_overwrite=True,
        requires_confirmation=True,
        network_access="none",
    ),
    requirements=ToolRequirements(operations=frozenset({"split_pages"}), preservation_policy="balanced"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("P-02",),
)
