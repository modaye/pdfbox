"""S-03: 移除密码（已知密码解密）。"""
from __future__ import annotations

from pathlib import Path

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class DecryptParams(StrictModel):
    source: InputDocument = Field(description="加密的 PDF")
    password: str = Field(min_length=1, description="已知打开密码或权限密码；仅内存使用")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: DecryptParams, ctx: PlanningContext) -> ExecutionPlan:
    plan = ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.decrypt",
        tool_version="1.0.0",
        operation="decrypt",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )
    if not plan.normalized_arguments.get("filename"):
        plan.normalized_arguments["filename"] = f"{Path(params.source.path).stem}_decrypted.pdf"
    return plan


TOOL = ToolDefinition(
    id="pdf.decrypt",
    version="1.0.0",
    schema_version=1,
    title="移除密码",
    description="提供已知密码后解密并输出新文件；密码错误返回稳定错误码。",
    params_model=DecryptParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/password", "options": {"widget": "password-field"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("high", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"decrypt"}), "guaranteed"),
    build_plan=build_plan,
    accepts_encrypted_source=True,
    catalog_refs=("S-03",),
)
