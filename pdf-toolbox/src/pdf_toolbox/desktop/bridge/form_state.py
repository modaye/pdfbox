"""JSON Schema + JSON Forms UI Schema driven form state for QML.

Pydantic v2 JSON Schema 2020-12 is the single source of truth; the UI Schema
only selects order, grouping and widget hints. QML renders a flat list of
FormField rows and writes values back through setField().
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, Property, Qt, Signal, Slot

from pdf_toolbox.application.registry import ToolDefinition

ROLE_PATH = Qt.ItemDataRole.UserRole + 1
ROLE_LABEL = Qt.ItemDataRole.UserRole + 2
ROLE_WIDGET = Qt.ItemDataRole.UserRole + 3
ROLE_REQUIRED = Qt.ItemDataRole.UserRole + 4
ROLE_DESCRIPTION = Qt.ItemDataRole.UserRole + 5
ROLE_CHOICES = Qt.ItemDataRole.UserRole + 6
ROLE_VALUE = Qt.ItemDataRole.UserRole + 7
ROLE_FIELD_TYPE = Qt.ItemDataRole.UserRole + 8
ROLE_SCOPE = Qt.ItemDataRole.UserRole + 9

ROLES = {
    ROLE_PATH: b"path",
    ROLE_LABEL: b"label",
    ROLE_WIDGET: b"widget",
    ROLE_REQUIRED: b"required",
    ROLE_DESCRIPTION: b"description",
    ROLE_CHOICES: b"choices",
    ROLE_VALUE: b"value",
    ROLE_FIELD_TYPE: b"fieldType",
    ROLE_SCOPE: b"scope",
}


@dataclass
class FormField:
    path: str
    label: str
    widget: str
    required: bool
    description: str
    choices: list[Any] = field(default_factory=list)
    value: Any = ""
    field_type: str = "string"
    scope: str = ""


def _resolve_pointer(root: dict[str, Any], pointer: str) -> dict[str, Any] | None:
    if not pointer.startswith("#/"):
        return None
    node: Any = root
    for raw in pointer[2:].split("/"):
        part = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            return None
    return node if isinstance(node, dict) else None


def _deref(root: dict[str, Any], node: dict[str, Any], depth: int = 0) -> dict[str, Any]:
    if depth > 8:
        return node
    if "$ref" in node:
        target = _resolve_pointer(root, node["$ref"])
        if target is not None:
            merged = dict(target)
            merged.update({k: v for k, v in node.items() if k != "$ref"})
            return _deref(root, merged, depth + 1)
    if "anyOf" in node:
        non_null = [b for b in node["anyOf"] if b.get("type") != "null"]
        if non_null:
            merged = dict(node)
            merged.pop("anyOf", None)
            merged.update(non_null[0])
            return _deref(root, merged, depth + 1)
    return node


def _human_label(name: str) -> str:
    labels = {
        "source": "源 PDF",
        "path": "文件路径",
        "password_ref": "密码引用",
        "output": "输出设置",
        "directory": "输出目录",
        "conflict": "同名冲突策略",
        "angle": "旋转角度",
        "ranges": "页码范围",
        "filename": "输出文件名",
        "user_password": "打开密码",
        "owner_password": "权限密码",
        "permissions": "允许的权限",
    }
    return labels.get(name, name.replace("_", " ").title())


def _infer_widget(name: str, node: dict[str, Any], hint: str | None) -> str:
    supported_hints = {
        "file-picker", "output-target-picker", "password-field",
        "page-range-picker", "file-list-picker",
    }
    if hint and hint not in supported_hints:
        return "unsupported"
    if hint == "file-picker":
        return "file"
    if hint == "output-target-picker":
        return "directory"
    if hint == "password-field":
        return "password"
    if hint == "page-range-picker":
        return "text"
    if hint == "file-list-picker":
        return "json"
    if "enum" in node:
        return "combo"
    node_type = node.get("type")
    if node_type == "array":
        items = _deref(node.get("items", {}), node.get("items", {}))
        if "enum" in items:
            return "multichoice"
        if items.get("type") == "string":
            return "list"
        return "json"
    if node_type == "boolean":
        return "checkbox"
    if node_type in ("integer", "number"):
        return "number"
    if "password" in name or "secret" in name:
        return "password"
    return "text"


def _default_value(node: dict[str, Any], widget: str) -> Any:
    if "default" in node:
        return node["default"]
    if widget == "checkbox":
        return False
    if widget == "list":
        return []
    if widget == "json":
        return [] if node.get("type") == "array" else {}
    if widget == "multichoice":
        return list(node.get("enum", []))
    if widget == "combo" and node.get("enum"):
        return node["enum"][0]
    return ""


def build_fields(schema: dict[str, Any], ui_schema: dict[str, Any]) -> list[FormField]:
    controls = _collect_controls(ui_schema)
    fields: list[FormField] = []
    seen: set[str] = set()

    for scope, options in controls:
        node = _deref(schema, _resolve_pointer(schema, scope) or {}, )
        if not node:
            continue
        hint = options.get("widget")
        top = scope.split("/properties/")[-1].split("/")[0]
        is_object = node.get("type") == "object" or "properties" in node
        if is_object and not node.get("properties"):
            # Free-form dict[str, ...]: edit as a JSON object string
            if top in seen:
                continue
            seen.add(top)
            fields.append(
                FormField(
                    path=top,
                    label=_human_label(top) + " (JSON)",
                    widget="json",
                    required=top in set(schema.get("required", [])),
                    description=str(node.get("description", "")),
                    value={},
                    field_type="object",
                    scope=scope,
                )
            )
        elif is_object:
            required = set(node.get("required", []))
            for prop_name, prop_schema in (node.get("properties") or {}).items():
                prop = _deref(schema, prop_schema)
                # Keep canonical dotted path rooted at top-level property name
                top = scope.split("/properties/")[-1].split("/")[0]
                path = f"{top}.{prop_name}"
                widget = _infer_widget(prop_name, prop, hint if prop_name == "path" or prop_name == "directory" else None)
                if path in seen:
                    continue
                seen.add(path)
                fields.append(
                    FormField(
                        path=path,
                        label=f"{_human_label(top)} · {_human_label(prop_name)}",
                        widget=widget,
                        required=prop_name in required,
                        description=str(prop.get("description", "")),
                        choices=list(prop.get("enum", []) or (prop.get("items") or {}).get("enum", [])),
                        value=_default_value(prop, widget),
                        field_type=str(prop.get("type", "string")),
                        scope=f"{scope}/properties/{prop_name}",
                    )
                )
        else:
            top = scope.split("/properties/")[-1].split("/")[0]
            widget = _infer_widget(top, node, hint)
            if top in seen:
                continue
            seen.add(top)
            fields.append(
                FormField(
                    path=top,
                    label=_human_label(top),
                    widget=widget,
                    required=top in set(schema.get("required", [])),
                    description=str(node.get("description", "")),
                    choices=list(node.get("enum", []) or (node.get("items") or {}).get("enum", [])),
                    value=_default_value(node, widget),
                    field_type=str(node.get("type", "string")),
                    scope=scope,
                )
            )
    return fields


def _collect_controls(node: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    result: list[tuple[str, dict[str, Any]]] = []
    if not isinstance(node, dict):
        return result
    if node.get("type") == "Control" and "scope" in node:
        result.append((node["scope"], node.get("options") or {}))
    for key in ("elements", "panels"):
        for child in node.get(key, []) or []:
            result.extend(_collect_controls(child))
    return result


class FormFieldModel(QAbstractListModel):
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._fields: list[FormField] = []

    def roleNames(self) -> dict[int, bytes]:
        return dict(ROLES)

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._fields)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or index.row() >= len(self._fields):
            return None
        f = self._fields[index.row()]
        mapping = {
            ROLE_PATH: f.path,
            ROLE_LABEL: f.label,
            ROLE_WIDGET: f.widget,
            ROLE_REQUIRED: f.required,
            ROLE_DESCRIPTION: f.description,
            ROLE_CHOICES: "|".join(str(c) for c in f.choices),
            ROLE_VALUE: (
                bool(f.value) if f.widget == "checkbox"
                else (json.dumps(f.value, ensure_ascii=False)
                      if f.widget == "json" or isinstance(f.value, dict)
                      else (",".join(str(v) for v in f.value) if isinstance(f.value, list)
                            else ("" if f.value is None else str(f.value))))
            ),
            ROLE_FIELD_TYPE: f.field_type,
            ROLE_SCOPE: f.scope,
        }
        if role == Qt.ItemDataRole.DisplayRole:
            return f.label
        return mapping.get(role)

    def set_value(self, path: str, value: Any) -> None:
        for row, f in enumerate(self._fields):
            if f.path == path:
                f.value = value
                idx = self.index(row, 0)
                self.dataChanged.emit(idx, idx)
                return

    def value(self, path: str) -> Any:
        for f in self._fields:
            if f.path == path:
                return f.value
        return None

    def reset(self, fields: list[FormField]) -> None:
        self.beginResetModel()
        self._fields = fields
        self.endResetModel()

    @property
    def fields(self) -> list[FormField]:
        return list(self._fields)


class FormState(QObject):
    fieldsChanged = Signal()
    paramsChanged = Signal()
    validationErrorChanged = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._model = FormFieldModel(self)
        self._tool_id = ""
        self._schema: dict[str, Any] = {}
        self._ui_schema: dict[str, Any] = {}
        self._validation_error = ""

    @Property(QObject, constant=True)
    def fields(self) -> FormFieldModel:
        return self._model

    @Property(str, notify=fieldsChanged)
    def toolId(self) -> str:
        return self._tool_id

    @Property(str, notify=validationErrorChanged)
    def validationError(self) -> str:
        return self._validation_error

    def _set_error(self, text: str) -> None:
        if text != self._validation_error:
            self._validation_error = text
            self.validationErrorChanged.emit(text)

    @Slot(str)
    def setTool(self, tool_id: str, registry) -> None:
        definition = registry.get(tool_id)
        self._tool_id = tool_id
        self._schema = definition.json_schema()
        self._ui_schema = dict(definition.ui_schema)
        self._model.reset(build_fields(self._schema, self._ui_schema))
        self._set_error("")
        self.fieldsChanged.emit()
        self.paramsChanged.emit()

    @Slot(str, str)
    def setField(self, path: str, value: str) -> None:
        model_field = next((f for f in self._model.fields if f.path == path), None)
        if model_field is None:
            return
        if model_field.widget == "json":
            text = str(value or "").strip()
            expected_array = model_field.field_type == "array"
            if not text:
                coerced: Any = [] if expected_array else {}
            else:
                try:
                    coerced = json.loads(text)
                    valid = isinstance(coerced, list) if expected_array else isinstance(coerced, dict)
                    if not valid:
                        expected = "数组" if expected_array else "对象"
                        raise ValueError(f"expected JSON {expected}")
                except (ValueError, TypeError):
                    expected = "数组" if expected_array else "对象"
                    self._set_error(f"{model_field.label}: 需要合法的 JSON {expected}")
                    return
        elif model_field.widget == "checkbox":
            coerced: Any = bool(value) if isinstance(value, bool) else str(value).lower() in ("true", "1", "yes")
        elif model_field.widget == "multichoice":
            coerced = [v for v in (value if isinstance(value, list) else str(value).split(",")) if v]
        elif model_field.widget == "list":
            raw_values = value if isinstance(value, list) else str(value).split(",")
            coerced = [str(v).strip() for v in raw_values if str(v).strip()]
        elif model_field.widget == "combo":
            raw = value
            choices = model_field.choices
            for choice in choices:
                if str(choice) == str(raw):
                    coerced = choice
                    break
            else:
                coerced = raw
            if model_field.field_type in ("integer", "number") and coerced != "":
                try:
                    coerced = int(coerced) if model_field.field_type == "integer" else float(coerced)
                except (TypeError, ValueError):
                    pass
        elif model_field.widget == "number":
            text = str(value).strip()
            if not text:
                coerced = None
            else:
                try:
                    coerced = int(text) if model_field.field_type == "integer" else float(text)
                except ValueError:
                    self._set_error(f"{model_field.label}: 需要数字")
                    return
        else:
            coerced = "" if value is None else str(value)
        self._model.set_value(path, coerced)
        self._set_error("")
        self.paramsChanged.emit()

    @Slot(str)
    def setChoice(self, path: str, choice: str) -> None:
        """Toggle one option in a multichoice field."""
        model_field = next((f for f in self._model.fields if f.path == path), None)
        if model_field is None or model_field.widget != "multichoice":
            return
        current = list(model_field.value or [])
        if choice in current:
            current.remove(choice)
        else:
            current.append(choice)
        self._model.set_value(path, current)
        self.paramsChanged.emit()

    @Slot(str, result=str)
    def fieldValue(self, path: str) -> str:
        model_field = next((f for f in self._model.fields if f.path == path), None)
        value = self._model.value(path)
        if value is None:
            return ""
        if isinstance(value, list):
            if model_field is not None and model_field.widget == "list":
                return ", ".join(str(v) for v in value)
            return json.dumps(value, ensure_ascii=False)
        return str(value)

    @Slot(str, str)
    def prefillDocument(self, path: str, directory: str) -> None:
        for f in self._model.fields:
            if f.path == "source.path" and path:
                self._model.set_value(f.path, path)
            elif f.path == "output.directory" and directory:
                self._model.set_value(f.path, directory)
        self.paramsChanged.emit()

    @Slot(result=str)
    def paramsJson(self) -> str:
        """Serialize flat form fields back to a nested strict Pydantic payload."""
        nested: dict[str, Any] = {}
        for f in self._model.fields:
            value = f.value
            if value is None or (isinstance(value, str) and not value.strip() and not f.required):
                continue
            if isinstance(value, dict) and not value and not f.required:
                continue
            if isinstance(value, list) and not value and not f.required:
                continue
            parts = f.path.split(".")
            cursor = nested
            for part in parts[:-1]:
                cursor = cursor.setdefault(part, {})
            cursor[parts[-1]] = value
        return json.dumps(nested, ensure_ascii=False)
