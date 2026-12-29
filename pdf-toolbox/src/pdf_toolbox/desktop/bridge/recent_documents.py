"""In-session recent documents model for the workbench."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    Property,
    QObject,
    Qt,
    Signal,
)

ROLE_PATH = Qt.ItemDataRole.UserRole + 1
ROLE_TITLE = Qt.ItemDataRole.UserRole + 2
ROLE_DIR = Qt.ItemDataRole.UserRole + 3

ROLES = {
    ROLE_PATH: b"path",
    ROLE_TITLE: b"title",
    ROLE_DIR: b"directory",
}


class RecentDocumentsModel(QAbstractListModel):
    countChanged = Signal()

    def __init__(self, parent: QObject | None = None, max_items: int = 8) -> None:
        super().__init__(parent)
        self._rows: list[dict[str, str]] = []
        self._max = max_items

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
        if role == Qt.ItemDataRole.DisplayRole:
            return row["title"]
        return {
            ROLE_PATH: row["path"],
            ROLE_TITLE: row["title"],
            ROLE_DIR: row["directory"],
        }.get(role)

    def touch(self, path: str, title: str = "") -> None:
        resolved = str(Path(path))
        name = title or Path(resolved).stem
        rows = [r for r in self._rows if r["path"] != resolved]
        rows.insert(
            0,
            {
                "path": resolved,
                "title": name,
                "directory": str(Path(resolved).parent),
            },
        )
        self._rows = rows[: self._max]
        self.beginResetModel()
        self.endResetModel()
        self.countChanged.emit()

    def update_title(self, path: str, title: str) -> None:
        if not title:
            return
        changed = False
        for row in self._rows:
            if row["path"] == path and row["title"] != title:
                row["title"] = title
                changed = True
        if changed and self._rows:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(len(self._rows) - 1, 0),
                [ROLE_TITLE],
            )
