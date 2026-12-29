"""Document state shared between AppContext and the native QtQuick.Pdf viewer.

Native QML `PdfDocument` owns the PDF handle, text selection, search highlights
and asynchronous page rendering (`QtQuick.Pdf` module). This bridge holds
application-level state (path, title, current page, errors) with explicit Qt
properties so QML bindings re-evaluate reliably.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Property, Signal, Slot


class PdfDocumentBridge(QObject):
    documentChanged = Signal(str)
    documentUrlChanged = Signal(str)
    titleChanged = Signal(str)
    authorChanged = Signal(str)
    pageCountChanged = Signal(int)
    currentPageChanged = Signal(int)
    errorChanged = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._document_path = ""
        self._document_url = QUrl()
        self._title = ""
        self._author = ""
        self._page_count = 0
        self._current_page = 0
        self._error = ""

    @Property(str, notify=documentChanged)
    def documentPath(self) -> str:
        return self._document_path

    @Property(str, notify=documentUrlChanged)
    def documentUrl(self) -> str:
        return self._document_url.toString()

    @Property(str, notify=titleChanged)
    def title(self) -> str:
        return self._title

    @Property(str, notify=authorChanged)
    def author(self) -> str:
        return self._author

    @Property(int, notify=pageCountChanged)
    def pageCount(self) -> int:
        return self._page_count

    @Property(int, notify=currentPageChanged)
    def currentPage(self) -> int:
        return self._current_page

    @currentPage.setter
    def currentPage(self, value: int) -> None:
        bounded = max(0, min(int(value), max(0, self._page_count - 1)))
        if bounded != self._current_page:
            self._current_page = bounded
            self.currentPageChanged.emit(bounded)

    @Property(str, notify=errorChanged)
    def errorString(self) -> str:
        return self._error

    def _set_error(self, text: str) -> None:
        if text != self._error:
            self._error = text
            self.errorChanged.emit(text)

    @Slot(str, result=bool)
    def openDocument(self, path: str) -> bool:
        resolved = str(Path(path).expanduser().resolve()) if path else ""
        self._document_path = resolved
        self._document_url = QUrl.fromLocalFile(resolved) if resolved else QUrl()
        self._title = ""
        self._author = ""
        self._page_count = 0
        self._current_page = 0
        self._set_error("")
        if resolved and not Path(resolved).is_file():
            self._set_error(f"文件不存在: {resolved}")
            self.documentChanged.emit("")
            self.documentUrlChanged.emit("")
            self.titleChanged.emit("")
            return False
        self.documentChanged.emit(resolved)
        self.documentUrlChanged.emit(self.documentUrl)
        self.titleChanged.emit("")
        self.pageCountChanged.emit(0)
        self.currentPageChanged.emit(0)
        return bool(resolved)

    @Slot()
    def closeDocument(self) -> None:
        self._document_path = ""
        self._document_url = QUrl()
        self._title = ""
        self._author = ""
        self._page_count = 0
        self._current_page = 0
        self._set_error("")
        self.documentChanged.emit("")
        self.documentUrlChanged.emit("")
        self.titleChanged.emit("")
        self.authorChanged.emit("")
        self.pageCountChanged.emit(0)

    @Slot(int, int, str, str, str)
    def setNativeStatus(
        self,
        status: int,
        page_count: int,
        title: str,
        author: str,
        error: str,
    ) -> None:
        """Called from QML PdfDocument.onStatusChanged to sync native state."""
        new_title = title or (Path(self._document_path).stem if self._document_path else "")
        if new_title != self._title:
            self._title = new_title
            self.titleChanged.emit(new_title)
        if author != self._author:
            self._author = author
            self.authorChanged.emit(author)
        self._page_count = max(0, int(page_count))
        self._current_page = min(self._current_page, max(0, self._page_count - 1))
        self._set_error(error or "")
        self.pageCountChanged.emit(self._page_count)
