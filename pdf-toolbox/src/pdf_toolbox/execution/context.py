"""Task context and unified result contract shared by all entrypoints."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence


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
    severity: str
    safe_message: str
    affected_artifact_id: str | None = None


@dataclass(frozen=True)
class EngineReport:
    engine_id: str
    engine_version: str
    verification: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolResult:
    task_id: str
    tool_id: str
    tool_version: str
    status: str
    artifacts: Sequence[Artifact]
    warnings: Sequence[ToolWarning]
    engine_report: EngineReport | None
    duration_ms: int
    payload: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "tool_id": self.tool_id,
            "tool_version": self.tool_version,
            "status": self.status,
            "artifacts": [vars(a) for a in self.artifacts],
            "warnings": [vars(w) for w in self.warnings],
            "engine_report": vars(self.engine_report) if self.engine_report else None,
            "duration_ms": self.duration_ms,
            "payload": dict(self.payload),
        }


class TaskContext:
    """Minimal M0 context. Later extended with checkpoint and resource budget."""

    def __init__(self, task_id: str, staging_dir: str) -> None:
        self.task_id = task_id
        self.staging_dir = staging_dir
        self._cancelled = False
        self.progress_events: list[dict[str, Any]] = []

    def is_cancelled(self) -> bool:
        return self._cancelled

    def request_cancel(self) -> None:
        self._cancelled = True

    def report_progress(self, stage: str, completed: int, total: int | None = None) -> None:
        self.progress_events.append(
            {"stage": stage, "completed": completed, "total": total}
        )

    def emit_log(self, level: str, code: str, safe_fields: Mapping[str, Any]) -> None:
        # Log safe fields only; never document content or secrets.
        pass
