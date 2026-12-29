"""P-01: 合并多个 PDF（含指定页范围）。"""
from __future__ import annotations

from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages, resolve_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class MergeInput(StrictModel):
    source: InputDocument = Field(description="待合并的 PDF")
    ranges: str | None = Field(default=None, description="可选页范围，如 1-3,5；留空表示全部页")


class MergeParams(StrictModel):
    inputs: list[MergeInput] = Field(min_length=2, description="按合并顺序排列的 PDF 列表")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str = Field(default="merged.pdf", description="输出文件名")
    import_outline: bool = Field(default=True, description="尽量导入书签大纲")


def build_plan(params: MergeParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.merge",
        tool_version="1.0.0",
        operation="merge_documents",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def source_paths(params: MergeParams) -> tuple[str, ...]:
    return tuple(item.source.path for item in params.inputs)


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    parsed = []
    for item in plan.normalized_arguments["inputs"]:
        path = item["source"]["path"]
        profile = profiles[path]
        if profile.page_count is None:
            raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, f"unknown page count: {path}")
        pages = resolve_pages(item["ranges"], profile.page_count) if item["ranges"] else all_pages(profile.page_count)
        parsed.append({"path": path, "pages": pages})
    plan.normalized_arguments["inputs_parsed"] = parsed


TOOL = ToolDefinition(
    id="pdf.merge",
    version="1.0.0",
    schema_version=1,
    title="合并多个 PDF",
    description="按指定顺序合并多个 PDF，可对每个来源指定页范围并尽量保留书签与表单。",
    params_model=MergeParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/inputs", "options": {"widget": "file-list-picker"}},
            {"type": "Control", "scope": "#/properties/filename"},
            {"type": "Control", "scope": "#/properties/import_outline"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"merge_documents"}), "balanced"),
    build_plan=build_plan,
    source_paths=source_paths,
    validate_plan=validate_plan,
    catalog_refs=("P-01",),
)
