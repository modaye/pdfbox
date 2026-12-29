"""ToolInvoker: the single entrypoint shared by GUI, CLI, MCP and Workflow.

M0 executes synchronously on the calling thread for short operations. The
control/data plane split and TaskManager/ExecutorSupervisor are added in M1;
no tool or entrypoint is permitted to bypass this class to write files.
"""
from __future__ import annotations

import shutil
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from pydantic import ValidationError

from pdf_toolbox.application.registry import PlanningContext, ToolRegistry
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.engines.contracts import ExecutionPlan, ProbeRequest
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.execution.context import Artifact, EngineReport, TaskContext, ToolResult, ToolWarning
from pdf_toolbox.transactions.file_tx import FileTransaction, capture_fingerprint, sha256_file


_MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".tiff": "image/tiff",
    ".tif": "image/tiff",
    ".bmp": "image/bmp",
    ".json": "application/json",
    ".zip": "application/zip",
}


def _media_type(output_kind: str, filename: str) -> str:
    if output_kind == "pdf":
        return "application/pdf"
    if output_kind == "text":
        return _MEDIA_TYPES.get(Path(filename).suffix.lower(), "text/plain")
    return _MEDIA_TYPES.get(Path(filename).suffix.lower(), "application/octet-stream")


@dataclass(frozen=True)
class AuthorizationContext:
    allow_overwrite: bool = False
    offline: bool = True
    allowed_output_roots: tuple[str, ...] = ()


class ToolInvoker:
    def __init__(self, registry: ToolRegistry, router: EngineRouter) -> None:
        self.registry = registry
        self.router = router

    def invoke(
        self,
        tool_id: str,
        params: Mapping[str, Any],
        caller: str = "cli",
        authorization: AuthorizationContext | None = None,
    ) -> ToolResult:
        started = time.perf_counter()
        auth = authorization or AuthorizationContext()
        task_id = uuid.uuid4().hex[:12]

        # 1. Registry & version
        definition = self.registry.get(tool_id)

        # 2. Pydantic / JSON Schema validation
        try:
            validated = definition.params_model.model_validate(dict(params))
        except ValidationError as exc:
            raise ToolError(ErrorCode.INVALID_PARAMS, "parameter validation failed", details_ref=str(exc)) from exc

        # 3. Policy
        if auth.offline and definition.policy.network_access != "none":
            raise ToolError(ErrorCode.POLICY_DENIED, "tool requires network access")
        paths = (
            definition.source_paths(validated)
            if definition.source_paths is not None
            else (getattr(validated, "source").path,)
        )
        source_path = Path(paths[0])
        if not source_path.is_file():
            raise ToolError(ErrorCode.INPUT_NOT_FOUND, "input PDF not found")

        output_dir = Path(getattr(validated, "output").directory) if hasattr(validated, "output") else source_path.parent
        conflict = getattr(validated, "output").conflict if hasattr(validated, "output") else "fail"
        if conflict == "replace_with_backup" and not auth.allow_overwrite:
            raise ToolError(ErrorCode.POLICY_DENIED, "overwrite is not authorized for this caller")
        if auth.allowed_output_roots:
            roots = [Path(r).resolve() for r in auth.allowed_output_roots]
            if not any(output_dir.resolve().is_relative_to(r) for r in roots):
                raise ToolError(ErrorCode.POLICY_DENIED, "output directory outside allowed roots")

        # 4. Staging on the target volume and planning
        staging_dir = Path(
            tempfile.mkdtemp(prefix=".pdf-toolbox-", dir=str(output_dir if definition.policy.writes_files else Path(tempfile.gettempdir())))
        )
        context = TaskContext(task_id, str(staging_dir))
        try:
            plan: ExecutionPlan = definition.build_plan(validated, PlanningContext(task_id, str(staging_dir)))
            engine = self.router.select(next(iter(definition.requirements.operations)), offline=auth.offline)
            source_fingerprints: list = []
            profiles = {}
            for path in paths:
                p = Path(path)
                if not p.is_file():
                    raise ToolError(ErrorCode.INPUT_NOT_FOUND, f"input PDF not found: {p.name}")
                fp = capture_fingerprint(p)
                try:
                    prof = engine.probe(ProbeRequest(path, fp))
                except ToolError as exc:
                    if exc.code == ErrorCode.PDF_PARSE_FAILED and definition.tolerates_parse_failure:
                        from pdf_toolbox.domain.documents import DocumentProfile

                        prof = DocumentProfile.unknown(
                            fp, engine.engine_id, engine.engine_version, exc.safe_message
                        )
                    else:
                        raise
                if prof.encrypted and prof.password_required and not definition.accepts_encrypted_source:
                    raise ToolError(
                        ErrorCode.PDF_ENCRYPTED_PASSWORD_REQUIRED,
                        "encrypted PDF requires password reference",
                    )
                source_fingerprints.append(fp)
                profiles[path] = prof
            if definition.validate_plan is not None:
                definition.validate_plan(plan, profiles)

            # 5. Execute in staging
            engine_data = engine.execute(plan, context)
            artifacts: list[Artifact] = []
            warnings: list[ToolWarning] = []
            verification: dict[str, Any] = {}

            if definition.policy.writes_files:
                # 6. Independent verification of every staged output
                for item in engine_data["staged_outputs"]:
                    if definition.output_kind == "pdf":
                        verification[item["filename"]] = engine.verify(
                            item["staged_path"],
                            item["expected_pages"],
                            password=plan.normalized_arguments.get("user_password"),
                            expect_encrypted=definition.expect_encrypted_output,
                        )
                    elif definition.output_kind == "text":
                        content = Path(item["staged_path"]).read_text(encoding="utf-8")
                        verification[item["filename"]] = {
                            "verifier": "utf8_text",
                            "characters": len(content),
                        }
                    else:
                        size = Path(item["staged_path"]).stat().st_size
                        if size <= 0:
                            raise ToolError(
                                ErrorCode.OUTPUT_VALIDATION_FAILED,
                                f"staged output is empty: {item['filename']}",
                            )
                        verification[item["filename"]] = {
                            "verifier": "file_bytes",
                            "size_bytes": size,
                        }
                # 7. Transaction commit
                tx = FileTransaction(task_id, staging_dir / ".pdf-toolbox-journal.json")
                for item in engine_data["staged_outputs"]:
                    tx.prepare(item["staged_path"], str(output_dir / item["filename"]))
                current_fps = [capture_fingerprint(p) for p in paths]
                resolved = tx.commit_all(source_fingerprints, current_fps, conflict=conflict)
                for item, final_path in zip(engine_data["staged_outputs"], resolved):
                    artifacts.append(
                        Artifact(
                            artifact_id=uuid.uuid4().hex[:12],
                            role="primary",
                            path=final_path,
                            media_type=_media_type(definition.output_kind, item["filename"]),
                            size_bytes=Path(final_path).stat().st_size,
                            sha256=sha256_file(final_path),
                            page_count=item["expected_pages"],
                            committed=True,
                        )
                    )
                engine_data = {
                    k: v for k, v in engine_data.items() if k != "staged_outputs"
                }
                engine_data["output_count"] = len(artifacts)
            else:
                verification["probe_engine"] = engine.engine_id

            return ToolResult(
                task_id=task_id,
                tool_id=tool_id,
                tool_version=definition.version,
                status="succeeded_with_warnings" if warnings else "succeeded",
                artifacts=artifacts,
                warnings=warnings,
                engine_report=EngineReport(engine.engine_id, engine.engine_version, verification),
                duration_ms=int((time.perf_counter() - started) * 1000),
                payload=dict(engine_data),
            )
        finally:
            shutil.rmtree(staging_dir, ignore_errors=True)


def build_default_invoker() -> ToolInvoker:
    """Canonical composition for CLI, GUI and MCP entrypoints."""
    from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
    from pdf_toolbox.tools import build_registry

    return ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))
