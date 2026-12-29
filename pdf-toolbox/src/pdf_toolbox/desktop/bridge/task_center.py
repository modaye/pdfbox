"""Task center: off-GUI-thread ToolInvoker execution and result model."""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QObject,
    Property,
    QRunnable,
    Qt,
    QThreadPool,
    Signal,
    Slot,
)

from pdf_toolbox.application.invoker import AuthorizationContext, ToolInvoker
from pdf_toolbox.domain.errors import ToolError
from pdf_toolbox.execution.context import ToolResult

ROLE_TASK_ID = Qt.ItemDataRole.UserRole + 1
ROLE_TOOL_ID = Qt.ItemDataRole.UserRole + 2
ROLE_STATUS = Qt.ItemDataRole.UserRole + 3
ROLE_DETAIL = Qt.ItemDataRole.UserRole + 4
ROLE_DURATION = Qt.ItemDataRole.UserRole + 5
ROLE_ARTIFACTS = Qt.ItemDataRole.UserRole + 6
ROLE_CREATED_AT = Qt.ItemDataRole.UserRole + 7

ROLES = {
    ROLE_TASK_ID: b"taskId",
    ROLE_TOOL_ID: b"toolId",
    ROLE_STATUS: b"status",
    ROLE_DETAIL: b"detail",
    ROLE_DURATION: b"durationMs",
    ROLE_ARTIFACTS: b"artifactsJson",
    ROLE_CREATED_AT: b"createdAt",
}


@dataclass
class TaskRow:
    task_id: str
    tool_id: str
    status: str
    detail: str = ""
    duration_ms: int = 0
    artifacts: list[dict[str, Any]] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))


class TaskListModel(QAbstractListModel):
    countChanged = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._rows: list[TaskRow] = []

    @Property(int, notify=countChanged)
    def count(self) -> int:
        return len(self._rows)

    def roleNames(self) -> dict[int, bytes]:
        return dict(ROLES)

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or index.row() >= len(self._rows):
            return None
        row = self._rows[index.row()]
        mapping = {
            ROLE_TASK_ID: row.task_id,
            ROLE_TOOL_ID: row.tool_id,
            ROLE_STATUS: row.status,
            ROLE_DETAIL: row.detail,
            ROLE_DURATION: row.duration_ms,
            ROLE_ARTIFACTS: json.dumps(row.artifacts, ensure_ascii=False),
            ROLE_CREATED_AT: row.created_at,
        }
        if role == Qt.ItemDataRole.DisplayRole:
            return f"{row.created_at} {row.tool_id} · {row.status}"
        return mapping.get(role)

    def add(self, row: TaskRow) -> int:
        self.beginInsertRows(QModelIndex(), 0, 0)
        self._rows.insert(0, row)
        self.endInsertRows()
        self.countChanged.emit()
        return 0

    def update(self, task_id: str, **changes: Any) -> None:
        for row_idx, row in enumerate(self._rows):
            if row.task_id == task_id:
                for key, value in changes.items():
                    setattr(row, key, value)
                idx = self.index(row_idx, 0)
                self.dataChanged.emit(idx, idx, [])
                return


class _ToolWorker(QObject, QRunnable):
    finished = Signal(str, object)
    failed = Signal(str, str)

    def __init__(self, invoker: ToolInvoker, task_id: str, tool_id: str, params: dict[str, Any], auth: AuthorizationContext):
        QObject.__init__(self)
        QRunnable.__init__(self)
        self.setAutoDelete(True)
        self._invoker = invoker
        self._task_id = task_id
        self._tool_id = tool_id
        self._params = params
        self._auth = auth

    def run(self) -> None:
        try:
            result = self._invoker.invoke(self._tool_id, self._params, caller="gui", authorization=self._auth)
        except ToolError as exc:
            code = exc.code.value if hasattr(exc.code, "value") else str(exc.code)
            self.failed.emit(self._task_id, f"[{code}] {exc.safe_message}")
        except Exception as exc:  # noqa: BLE001 - boundary to QML, must not crash GUI thread
            self.failed.emit(self._task_id, f"{type(exc).__name__}: {exc}")
        else:
            self.finished.emit(self._task_id, result)


class TaskRunner(QObject):
    taskCompleted = Signal(object)
    artifactProduced = Signal(str)
    runningCountChanged = Signal()
    lastTaskChanged = Signal()

    def __init__(self, invoker: ToolInvoker, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._invoker = invoker
        self._model = TaskListModel(self)
        self._pool = QThreadPool(self)
        self._pool.setMaxThreadCount(2)

    @Property(QObject, constant=True)
    def tasks(self) -> TaskListModel:
        return self._model

    @Property(int, notify=runningCountChanged)
    def runningCount(self) -> int:
        return sum(1 for row in self._model._rows if row.status == "running")

    def _latest(self) -> TaskRow | None:
        return self._model._rows[0] if self._model._rows else None

    @Property(str, notify=lastTaskChanged)
    def lastToolId(self) -> str:
        row = self._latest()
        return row.tool_id if row else ""

    @Property(str, notify=lastTaskChanged)
    def lastStatus(self) -> str:
        row = self._latest()
        return row.status if row else ""

    @Property(str, notify=lastTaskChanged)
    def lastDetail(self) -> str:
        row = self._latest()
        return row.detail if row else ""

    @Property(str, notify=lastTaskChanged)
    def lastArtifactsJson(self) -> str:
        row = self._latest()
        return json.dumps(row.artifacts, ensure_ascii=False) if row else "[]"

    @Slot(str, str, result=str)
    def submit(self, tool_id: str, params_json: str) -> str:
        """Validate JSON locally, queue execution, and return the task id."""
        try:
            params = json.loads(params_json)
            if not isinstance(params, dict):
                raise ValueError("参数必须是 JSON 对象")
        except (ValueError, TypeError) as exc:
            self._model.add(TaskRow(uuid.uuid4().hex[:8], tool_id, "failed", f"参数 JSON 无效: {exc}"))
            return ""
        task_id = uuid.uuid4().hex[:12]
        self._model.add(TaskRow(task_id, tool_id, "running", "执行中…"))
        self.runningCountChanged.emit()
        self.lastTaskChanged.emit()
        output = params.get("output") or {}
        allow_overwrite = output.get("conflict") == "replace_with_backup" if isinstance(output, dict) else False
        auth = AuthorizationContext(allow_overwrite=allow_overwrite)
        worker = _ToolWorker(self._invoker, task_id, tool_id, params, auth)
        worker.finished.connect(self._on_finished)
        worker.failed.connect(self._on_failed)
        self._pool.start(worker)
        return task_id

    def _on_finished(self, task_id: str, result: ToolResult) -> None:
        artifacts = [
            {
                "path": a.path,
                "name": a.path.split("/")[-1].split("\\")[-1],
                "size_bytes": a.size_bytes,
                "page_count": a.page_count,
            }
            for a in result.artifacts
        ]
        for a in result.artifacts:
            if a.media_type == "application/pdf":
                self.artifactProduced.emit(a.path)
        self._model.update(
            task_id,
            status=result.status,
            detail=f"{len(artifacts)} 个输出 · {result.engine_report.engine_id}",
            duration_ms=result.duration_ms,
            artifacts=artifacts,
        )
        self.runningCountChanged.emit()
        self.lastTaskChanged.emit()
        self.taskCompleted.emit(result)

    def _on_failed(self, task_id: str, message: str) -> None:
        self._model.update(task_id, status="failed", detail=message)
        self.runningCountChanged.emit()
        self.lastTaskChanged.emit()
