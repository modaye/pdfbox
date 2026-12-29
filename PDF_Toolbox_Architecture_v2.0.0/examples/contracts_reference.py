"""Reference-only contract sketch for PDF Toolbox 2.0.

This file demonstrates the intended boundary and is not a drop-in implementation.
Keep Qt types, concrete PDF library objects, open file handles and secrets out of
these shared contracts.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Literal, Mapping, Protocol, Sequence

from pydantic import BaseModel, ConfigDict, Field


class InputDocument(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    path: str = Field(min_length=1, description="Path to a local PDF input")
    password_ref: str | None = Field(
        default=None,
        description="Reference to an OS-protected secret; never the password itself",
    )


class OutputPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    directory: str = Field(min_length=1)
    conflict: Literal["fail", "auto_rename", "replace_with_backup"] = "fail"


class PageRange(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    start: int = Field(ge=1, description="1-based inclusive page number")
    end: int = Field(ge=1, description="1-based inclusive page number")


class SplitParams(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source: InputDocument
    ranges: list[PageRange] = Field(min_length=1)
    output: OutputPolicy


@dataclass(frozen=True)
class ToolPolicy:
    risk_level: Literal["low", "medium", "high", "critical"]
    writes_files: bool
    may_overwrite: bool
    requires_confirmation: bool
    network_access: Literal["none", "explicit_opt_in"]
    default_channels: tuple[str, ...]


@dataclass(frozen=True)
class ToolRequirements:
    operations: frozenset[str]
    required_features: frozenset[str] = frozenset()
    preservation_policy: Literal["strict", "balanced", "best_effort"] = "balanced"


@dataclass(frozen=True)
class ExecutionPlan:
    plan_id: str
    tool_id: str
    tool_version: str
    normalized_arguments: Mapping[str, Any]
    operations: tuple[Mapping[str, Any], ...]
    output_contract: Mapping[str, Any]
    resource_budget: Mapping[str, Any]


@dataclass(frozen=True)
class Artifact:
    artifact_id: str
    role: str
    path: str
    media_type: str
    size_bytes: int
    sha256: str
    page_count: int | None
    committed: bool


@dataclass(frozen=True)
class ToolWarning:
    code: str
    severity: Literal["info", "warning", "critical"]
    safe_message: str
    affected_artifact_id: str | None = None


@dataclass(frozen=True)
class ToolResult:
    task_id: str
    tool_id: str
    tool_version: str
    status: Literal["succeeded", "succeeded_with_warnings"]
    artifacts: Sequence[Artifact]
    warnings: Sequence[ToolWarning]
    engine_report: Mapping[str, Any]
    duration_ms: int


@dataclass(frozen=True)
class PlanningContext:
    caller_channel: Literal["gui", "cli", "mcp", "workflow"]
    policy_profile: str


@dataclass(frozen=True)
class ToolDefinition:
    id: str
    version: str
    schema_version: int
    title: str
    description: str
    params_model: type[BaseModel]
    ui_schema: Mapping[str, Any]
    policy: ToolPolicy
    requirements: ToolRequirements
    build_plan: Callable[[BaseModel, PlanningContext], ExecutionPlan]


class TaskContext(Protocol):
    def is_cancelled(self) -> bool: ...
    def report_progress(self, stage: str, completed: int, total: int | None = None) -> None: ...
    def emit_log(self, level: str, code: str, safe_fields: Mapping[str, Any]) -> None: ...


class EngineAdapter(Protocol):
    engine_id: str
    engine_version: str

    def get_capabilities(self) -> Mapping[str, Any]: ...
    def execute(self, plan: ExecutionPlan, context: TaskContext) -> Mapping[str, Any]: ...
    def verify(self, output_path: str, output_contract: Mapping[str, Any]) -> Mapping[str, Any]: ...
