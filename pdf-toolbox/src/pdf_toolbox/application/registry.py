"""ToolDefinition and ToolRegistry — the single source of truth for all entrypoints."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Literal, Mapping

from pydantic import BaseModel

from pdf_toolbox.application.interaction import (
    DEFAULT_PROFILE,
    InteractionProfile,
    validate_profile,
)
from pdf_toolbox.domain.documents import DocumentProfile
from pdf_toolbox.engines.contracts import ExecutionPlan


@dataclass(frozen=True)
class ToolPolicy:
    risk_level: Literal["low", "medium", "high", "critical"]
    writes_files: bool
    may_overwrite: bool
    requires_confirmation: bool
    network_access: Literal["none", "explicit_opt_in"]
    default_channels: tuple[str, ...] = ("gui", "cli", "mcp", "workflow")


@dataclass(frozen=True)
class ToolRequirements:
    operations: frozenset[str]
    preservation_policy: Literal["strict", "balanced", "best_effort"] = "balanced"


@dataclass(frozen=True)
class PlanningContext:
    task_id: str
    staging_workspace: str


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
    output_kind: Literal["pdf", "text", "images", "archive"] = "pdf"
    tolerates_parse_failure: bool = False
    accepts_encrypted_source: bool = False
    expect_encrypted_output: bool = False
    source_paths: Callable[[BaseModel], tuple[str, ...]] | None = None
    validate_plan: Callable[[ExecutionPlan, Mapping[str, DocumentProfile]], None] | None = None
    catalog_refs: tuple[str, ...] = ()
    interaction: InteractionProfile = DEFAULT_PROFILE

    def json_schema(self) -> dict[str, Any]:
        schema = self.params_model.model_json_schema()
        schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        return schema


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        if tool.id in self._tools:
            raise ValueError(f"duplicate tool id: {tool.id}")
        validate_profile(tool.interaction)
        self._tools[tool.id] = tool

    def get(self, tool_id: str) -> ToolDefinition:
        try:
            return self._tools[tool_id]
        except KeyError as exc:
            raise KeyError(f"unknown tool: {tool_id}") from exc

    def list(self) -> list[ToolDefinition]:
        return list(self._tools.values())
