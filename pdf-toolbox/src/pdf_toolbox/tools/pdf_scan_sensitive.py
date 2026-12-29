"""S-19: 敏感信息扫描（关键词 / 正则 / 元数据），输出 JSON 报告。"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class ScanSensitiveParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    keywords: list[str] = Field(default_factory=list, description="要查找的关键词列表（字面匹配）")
    regex: str | None = Field(default=None, description="正则表达式（可选）")
    case_sensitive: bool = Field(default=False, description="是否区分大小写")
    include_metadata: bool = Field(default=True, description="同时检查文档元数据（标题/作者/主题/关键词等）")
    context_chars: int = Field(default=24, ge=0, le=200, description="命中处前后附带的上下文字符数")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出 JSON 文件名")


def build_plan(params: ScanSensitiveParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.scan_sensitive",
        tool_version="1.0.0",
        operation="scan_sensitive",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    source = args["source"]["path"]
    profile = profiles[source]
    if profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    keywords = [k for k in args["keywords"] if k]
    if not keywords and not args["regex"]:
        raise ToolError(ErrorCode.INVALID_PARAMS, "provide at least one keyword or a regex")
    if args["regex"]:
        try:
            re.compile(args["regex"])
        except re.error as exc:
            raise ToolError(ErrorCode.INVALID_PARAMS, f"invalid regular expression: {exc}") from exc
    args["keywords"] = keywords
    if not args.get("filename"):
        args["filename"] = f"{Path(source).stem}_sensitive_scan.json"


TOOL = ToolDefinition(
    id="pdf.scan_sensitive",
    version="1.0.0",
    schema_version=1,
    title="敏感信息扫描",
    description="在页面文本与文档元数据中查找关键词或正则命中，输出带页码与上下文的 JSON 报告（只读，不修改文件）。",
    params_model=ScanSensitiveParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/keywords"},
            {"type": "Control", "scope": "#/properties/regex"},
            {"type": "Control", "scope": "#/properties/case_sensitive"},
            {"type": "Control", "scope": "#/properties/include_metadata"},
            {"type": "Control", "scope": "#/properties/context_chars"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("low", True, True, False, "none"),
    requirements=ToolRequirements(frozenset({"scan_sensitive"}), "not_applicable"),
    output_kind="text",
    build_plan=build_plan,
    validate_plan=validate_plan,
    catalog_refs=("S-19",),
)
