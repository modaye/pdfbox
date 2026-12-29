"""Tool catalog model exposing ToolRegistry to QML."""
from __future__ import annotations

import json
from typing import Any

from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, Qt

from pdf_toolbox.application.registry import ToolDefinition, ToolRegistry

ROLE_TOOL_ID = Qt.ItemDataRole.UserRole + 1
ROLE_TITLE = Qt.ItemDataRole.UserRole + 2
ROLE_DESCRIPTION = Qt.ItemDataRole.UserRole + 3
ROLE_CATEGORY = Qt.ItemDataRole.UserRole + 4
ROLE_RISK = Qt.ItemDataRole.UserRole + 5
ROLE_REFS = Qt.ItemDataRole.UserRole + 6
ROLE_SCHEMA = Qt.ItemDataRole.UserRole + 7
ROLE_UI_SCHEMA = Qt.ItemDataRole.UserRole + 8
ROLE_TEMPLATE = Qt.ItemDataRole.UserRole + 9

ROLES = {
    ROLE_TOOL_ID: b"toolId",
    ROLE_TITLE: b"title",
    ROLE_DESCRIPTION: b"description",
    ROLE_CATEGORY: b"category",
    ROLE_RISK: b"riskLevel",
    ROLE_REFS: b"catalogRefs",
    ROLE_SCHEMA: b"schemaJson",
    ROLE_UI_SCHEMA: b"uiSchemaJson",
    ROLE_TEMPLATE: b"template",
}

_CATEGORY_BY_PREFIX = {
    "P": "页面与文件",
    "C": "文本与转换",
    "Z": "压缩与优化",
    "Q": "检查与修复",
    "S": "安全与权限",
    "F": "表单",
    "O": "OCR",
    "A": "批注与标记",
    "M": "元数据",
}


def category_for(tool: ToolDefinition) -> str:
    for ref in tool.catalog_refs:
        prefix = ref[:1]
        if prefix in _CATEGORY_BY_PREFIX:
            return _CATEGORY_BY_PREFIX[prefix]
    return "其他"


class ToolCatalogModel(QAbstractListModel):
    def __init__(self, registry: ToolRegistry, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._tools = registry.list()

    def roleNames(self) -> dict[int, bytes]:
        return dict(ROLES)

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._tools)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or index.row() >= len(self._tools):
            return None
        tool = self._tools[index.row()]
        mapping = {
            ROLE_TOOL_ID: tool.id,
            ROLE_TITLE: tool.title,
            ROLE_DESCRIPTION: tool.description,
            ROLE_CATEGORY: category_for(tool),
            ROLE_RISK: tool.policy.risk_level,
            ROLE_REFS: ", ".join(tool.catalog_refs),
            ROLE_SCHEMA: json.dumps(tool.json_schema(), ensure_ascii=False),
            ROLE_UI_SCHEMA: json.dumps(tool.ui_schema, ensure_ascii=False),
            ROLE_TEMPLATE: tool.interaction.template,
        }
        if role == Qt.ItemDataRole.DisplayRole:
            return tool.title
        return mapping.get(role)

    @property
    def tools(self) -> list[ToolDefinition]:
        return list(self._tools)
