"""Schema, UI Schema and traceability contract tests (CI Gate)."""
from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from pdf_toolbox.tools import build_registry

REGISTERED_WIDGETS = {
    "file-picker",
    "file-list-picker",
    "page-range-picker",
    "output-target-picker",
    "password-field",
}


def _scopes(elements: list[dict]) -> list[str]:
    found = []
    for el in elements:
        if el.get("type") == "Control":
            found.append(el["scope"])
        if "elements" in el:
            found.extend(_scopes(el["elements"]))
    return found


def test_all_tool_schemas_valid_draft_2020_12():
    registry = build_registry()
    assert len(registry.list()) >= 2
    for tool in registry.list():
        schema = tool.json_schema()
        assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        Draft202012Validator.check_schema(schema)
        assert tool.version and tool.schema_version >= 1
        assert tool.catalog_refs, f"{tool.id} must map to checklist IDs"


def test_ui_schema_scopes_and_widgets():
    registry = build_registry()
    for tool in registry.list():
        schema = tool.json_schema()
        for scope in _scopes(tool.ui_schema["elements"]):
            assert scope.startswith("#/properties/")
            prop = scope.removeprefix("#/properties/")
            assert prop in schema["properties"], f"{tool.id}: missing property {prop}"
        for scope in _scopes(tool.ui_schema["elements"]):
            widget = None
            # locate element carrying this scope
            def find(el):
                if el.get("scope") == scope:
                    return el.get("options", {}).get("widget")
                for child in el.get("elements", []):
                    w = find(child)
                    if w:
                        return w
                return None
            widget = find(tool.ui_schema)
            if widget:
                assert widget in REGISTERED_WIDGETS, f"unregistered widget {widget}"


def test_checklist_traceability_refs_exist():
    checklist = (Path(__file__).resolve().parents[2] / "PDF_TOOLBOX_CHECKLIST.md").read_text(encoding="utf-8")
    for tool in build_registry().list():
        for ref in tool.catalog_refs:
            assert f"| {ref} |" in checklist, f"catalog_ref {ref} not in checklist"
