"""Aggregate context object exposed to QML as `app`."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Property, QUrl, Signal, Slot

from pdf_toolbox.application.invoker import ToolInvoker
from pdf_toolbox.application.registry import ToolRegistry
from pdf_toolbox.desktop.bridge.form_state import FormState
from pdf_toolbox.desktop.bridge.pdf_document_bridge import PdfDocumentBridge
from pdf_toolbox.desktop.bridge.recent_documents import RecentDocumentsModel
from pdf_toolbox.desktop.bridge.task_center import TaskRunner
from pdf_toolbox.desktop.bridge.tool_catalog_model import ToolCatalogModel


class AppContext(QObject):
    openFileRequested = Signal(str)
    viewChanged = Signal()

    VIEWS = ("workbench", "document", "tools", "batch", "tasks")

    def __init__(self, registry: ToolRegistry, invoker: ToolInvoker, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.registry = registry
        self.invoker = invoker
        self._view = "workbench"
        self._catalog = ToolCatalogModel(registry, self)
        self._pdf = PdfDocumentBridge(self)
        self._form = FormState(self)
        self._tasks = TaskRunner(invoker, self)
        self._recent = RecentDocumentsModel(self)
        self._tasks.artifactProduced.connect(self._on_artifact_produced)
        self._pdf.documentChanged.connect(self._on_document_changed)
        self._pdf.titleChanged.connect(self._on_title_changed)

    @Property(QObject, constant=True)
    def catalog(self) -> ToolCatalogModel:
        return self._catalog

    @Property(QObject, constant=True)
    def pdf(self) -> PdfDocumentBridge:
        return self._pdf

    @Property(QObject, constant=True)
    def form(self) -> FormState:
        return self._form

    @Property(QObject, constant=True)
    def tasks(self) -> TaskRunner:
        return self._tasks

    @Property(QObject, constant=True)
    def recent(self) -> RecentDocumentsModel:
        return self._recent

    @Property(str, notify=viewChanged)
    def view(self) -> str:
        return self._view

    @Slot(str)
    def setView(self, view: str) -> None:
        if view in self.VIEWS and view != self._view:
            self._view = view
            self.viewChanged.emit()

    def _on_document_changed(self, path: str) -> None:
        if path:
            self._form.prefillDocument(path, str(Path(path).parent))
            self._recent.touch(path, self._pdf.title or "")

    def _on_title_changed(self, title: str) -> None:
        if self._pdf.documentPath and title:
            self._recent.update_title(self._pdf.documentPath, title)

    def _on_artifact_produced(self, path: str) -> None:
        self.openFileRequested.emit(path)

    @Slot(str, result=str)
    def localFileUrl(self, path: str) -> str:
        """Convert a local filesystem path to a correctly escaped file URL for QML."""
        if not path:
            return ""
        return QUrl.fromLocalFile(str(Path(path).expanduser().resolve())).toString()

    @Slot("QUrl", result=str)
    def urlToLocal(self, url) -> str:
        if isinstance(url, QUrl):
            return url.toLocalFile()
        return QUrl(str(url)).toLocalFile()

    @Slot(str, result=bool)
    def openPdf(self, path: str) -> bool:
        return self._pdf.openDocument(path)

    @Slot(str, result=bool)
    def openDocument(self, path: str) -> bool:
        """Open a document and navigate the desktop shell to the reader."""
        opened = self._pdf.openDocument(path)
        if opened:
            self.setView("document")
        return opened

    @Slot(str)
    def selectTool(self, tool_id: str) -> None:
        self._form.setTool(tool_id, self.registry)
        # Keep the open document bound to the newly selected tool.
        if self._pdf.documentPath:
            self._form.prefillDocument(
                self._pdf.documentPath, str(Path(self._pdf.documentPath).parent)
            )

    @Slot()
    def resetForm(self) -> None:
        """Restore defaults for the active tool and re-apply document prefill."""
        tool_id = self._form.toolId
        if not tool_id:
            return
        self._form.setTool(tool_id, self.registry)
        if self._pdf.documentPath:
            self._form.prefillDocument(
                self._pdf.documentPath, str(Path(self._pdf.documentPath).parent)
            )

    @Slot(str, str, result=str)
    def runTool(self, tool_id: str, params_json: str) -> str:
        return self._tasks.submit(tool_id, params_json)

    @Slot(result=str)
    def toolIds(self) -> str:
        return ",".join(t.id for t in self.registry.list())
