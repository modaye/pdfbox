"""S-21: 文件 SHA-256 哈希与完整性校验（输出 JSON 报告）。"""
from __future__ import annotations

from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class HashParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    expected_sha256: str | None = Field(default=None, description="用于完整性比对的期望 SHA-256 值")
    filename: str | None = Field(default=None, description="输出 JSON 文件名")
    output: OutputPolicy = Field(description="输出目录与冲突策略")


def build_plan(params: HashParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.hash",
        tool_version="1.0.0",
        operation="hash",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    expected = args.get("expected_sha256")
    if expected is not None:
        cleaned = expected.strip().replace(" ", "")
        if len(cleaned) != 64 or any(ch not in "0123456789abcdefABCDEF" for ch in cleaned):
            raise ToolError(ErrorCode.INVALID_PARAMS, "expected_sha256 must be a 64-char hex digest")
        args["expected_sha256"] = cleaned.lower()
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_sha256.json"


TOOL = ToolDefinition(
    id="pdf.hash",
    version="1.0.0",
    schema_version=1,
    title="SHA-256 哈希与完整性校验",
    description="计算 PDF 的 SHA-256 摘要与文件信息，可输入期望哈希比对完整性，输出 JSON 报告；只读不修改文件。",
    params_model=HashParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/expected_sha256"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"hash"}), "not_applicable"),
    build_plan=build_plan,
    validate_plan=validate_plan,
    output_kind="text",
    catalog_refs=("S-21",),
)
