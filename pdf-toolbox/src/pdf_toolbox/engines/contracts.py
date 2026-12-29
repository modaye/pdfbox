"""Engine Adapter protocol and capability declaration."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Protocol

from pdf_toolbox.domain.documents import DocumentFingerprint, DocumentProfile
from pdf_toolbox.execution.context import TaskContext


@dataclass(frozen=True)
class EngineCapabilities:
    engine_id: str
    engine_version: str
    operations: frozenset[str]
    platforms: frozenset[str]
    preservation: Mapping[str, str]
    needs_network: bool = False
    needs_external_binary: bool = False
    license_policy_id: str = "TierA"


@dataclass(frozen=True)
class ProbeRequest:
    path: str
    fingerprint: DocumentFingerprint


@dataclass(frozen=True)
class ExecutionPlan:
    plan_id: str
    tool_id: str
    tool_version: str
    operation: str
    normalized_arguments: Mapping[str, Any]
    staging_workspace: str


class EngineAdapter(Protocol):
    engine_id: str
    engine_version: str

    def probe(self, request: ProbeRequest) -> DocumentProfile: ...
    def get_capabilities(self) -> EngineCapabilities: ...
    def execute(self, plan: ExecutionPlan, context: TaskContext) -> Mapping[str, Any]: ...
    def verify(
        self,
        output_path: str,
        expected_pages: int | None,
        password: str | None = None,
        expect_encrypted: bool = False,
    ) -> Mapping[str, Any]: ...
