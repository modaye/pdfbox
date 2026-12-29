"""S-01 / S-02: 添加打开密码（AES-256）与设置权限位。"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan

Permission = Literal[
    "print", "modify", "extract", "annotate",
    "fill_forms", "accessibility", "assemble", "print_high_res",
]
ALL_PERMISSIONS: list[Permission] = [
    "print", "modify", "extract", "annotate",
    "fill_forms", "accessibility", "assemble", "print_high_res",
]


class EncryptParams(StrictModel):
    source: InputDocument = Field(description="源 PDF")
    user_password: str = Field(min_length=1, description="打开密码；仅内存使用，不写入日志或任务记录")
    owner_password: str | None = Field(default=None, description="权限密码；留空则同打开密码")
    permissions: list[Permission] = Field(
        default_factory=lambda: list(ALL_PERMISSIONS),
        description="允许的权限位；空列表表示仅允许打开，禁止打印/复制/修改等",
    )
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: EncryptParams, ctx: PlanningContext) -> ExecutionPlan:
    plan = ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.encrypt",
        tool_version="1.0.0",
        operation="encrypt",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )
    if not plan.normalized_arguments.get("filename"):
        plan.normalized_arguments["filename"] = f"{Path(params.source.path).stem}_encrypted.pdf"
    return plan


TOOL = ToolDefinition(
    id="pdf.encrypt",
    version="1.0.0",
    schema_version=1,
    title="加密与权限设置",
    description="以 AES-256 添加打开密码并写入权限位；输出独立验证无密码不可打开。",
    params_model=EncryptParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/user_password", "options": {"widget": "password-field"}},
            {"type": "Control", "scope": "#/properties/owner_password", "options": {"widget": "password-field"}},
            {"type": "Control", "scope": "#/properties/permissions"},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("high", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"encrypt"}), "guaranteed"),
    build_plan=build_plan,
    expect_encrypted_output=True,
    catalog_refs=("S-01", "S-02"),
)
