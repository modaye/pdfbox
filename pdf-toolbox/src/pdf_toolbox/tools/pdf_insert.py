"""P-05: 插入/导入其他 PDF 的页（含可指定页范围）。"""
from __future__ import annotations

from typing import Mapping

from pydantic import Field

from pdf_toolbox.application.registry import PlanningContext, ToolDefinition, ToolPolicy, ToolRequirements
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.operations.page_selection import all_pages, resolve_pages
from pdf_toolbox.domain.value_objects import InputDocument, OutputPolicy, StrictModel
from pdf_toolbox.engines.contracts import ExecutionPlan


class InsertParams(StrictModel):
    source: InputDocument = Field(description="目标 PDF")
    insert_from: InputDocument = Field(description="要导入页面的来源 PDF")
    position: int = Field(ge=0, description="插入位置：0=开头，1=第1页之后，...，N=末尾")
    ranges: str | None = Field(default=None, description="来源 PDF 的页范围；留空表示全部页")
    output: OutputPolicy = Field(description="输出目录与冲突策略")
    filename: str | None = Field(default=None, description="输出文件名")


def build_plan(params: InsertParams, ctx: PlanningContext) -> ExecutionPlan:
    return ExecutionPlan(
        plan_id=ctx.task_id,
        tool_id="pdf.insert",
        tool_version="1.0.0",
        operation="merge_documents",
        normalized_arguments=params.model_dump(),
        staging_workspace=ctx.staging_workspace,
    )


def source_paths(params: InsertParams) -> tuple[str, ...]:
    return (params.source.path, params.insert_from.path)


def validate_plan(plan: ExecutionPlan, profiles: Mapping[str, DocumentProfile]) -> None:
    args = plan.normalized_arguments
    target_profile = profiles[args["source"]["path"]]
    src_profile = profiles[args["insert_from"]["path"]]
    if target_profile.page_count is None or src_profile.page_count is None:
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unknown page count")
    if args["position"] > target_profile.page_count:
        raise ToolError(ErrorCode.INVALID_PARAMS, "position exceeds target page count")
    imported = (
        resolve_pages(args["ranges"], src_profile.page_count)
        if args["ranges"]
        else all_pages(src_profile.page_count)
    )
    target_pages = all_pages(target_profile.page_count)
    target_path = args["source"]["path"]
    src_path = args["insert_from"]["path"]
    insert_at = args["position"]
    segments: list[dict[str, object]] = []
    if insert_at > 0:
        segments.append({"path": target_path, "pages": target_pages[:insert_at]})
    segments.append({"path": src_path, "pages": imported})
    if insert_at < len(target_pages):
        segments.append({"path": target_path, "pages": target_pages[insert_at:]})
    args["inputs_parsed"] = segments
    args["import_outline"] = False
    if not args.get("filename"):
        args["filename"] = "inserted.pdf"


TOOL = ToolDefinition(
    id="pdf.insert",
    version="1.0.0",
    schema_version=1,
    title="插入/导入其他 PDF 的页",
    description="将另一个 PDF 的指定页插入到目标文档的指定位置，输出新文件。",
    params_model=InsertParams,
    ui_schema={
        "type": "VerticalLayout",
        "elements": [
            {"type": "Control", "scope": "#/properties/source", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/insert_from", "options": {"widget": "file-picker"}},
            {"type": "Control", "scope": "#/properties/position"},
            {"type": "Control", "scope": "#/properties/ranges", "options": {"widget": "page-range-picker"}},
            {"type": "Control", "scope": "#/properties/output", "options": {"widget": "output-target-picker"}},
        ],
    },
    policy=ToolPolicy("medium", True, True, True, "none"),
    requirements=ToolRequirements(frozenset({"merge_documents"}), "balanced"),
    build_plan=build_plan,
    source_paths=source_paths,
    validate_plan=validate_plan,
    catalog_refs=("P-05",),
)
