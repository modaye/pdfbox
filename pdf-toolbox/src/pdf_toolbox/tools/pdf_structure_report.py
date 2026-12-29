"""M-03: 全量结构报告（版本/加密/权限/字体/附件/书签/表单/链接/页面尺寸，输出 JSON）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class StructureReportParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    password: str | None = Field(default=None, description="加密 PDF 的打开密码（可选）")
    filename: str | None = Field(default=None, description="输出 JSON 文件名")
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: StructureReportParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.structure_report",
        tool_version="1.0.0",
        operation="structure_report",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None and not profile.encrypted:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_structure.json"


TOOL = ToolDefinition(
    id="pdf.structure_report",
    version="1.0.0",
    schema_version=1,
    title="文档全量结构报告",
    description="输出 JSON 结构报告：PDF 版本、加密算法与权限位、页面尺寸/旋转、元数据、书签、表单、字体嵌入、附件与链接统计；只读不修改文件。",
    params_model=StructureReportParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/password", "options": {"widget": "password-field"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"structure_report"}), "not_applicable"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    output_kind="text",
    accepts_encrypted_source=True,
    catalog_refs=("M-03",),
)
