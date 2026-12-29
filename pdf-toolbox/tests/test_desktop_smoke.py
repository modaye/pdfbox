"""Workstream A: PySide6 + QML desktop smoke, reader and task-chain tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from PySide6.QtCore import Qt

from pdf_toolbox.desktop.main import build_app


@pytest.fixture
def desktop(qtbot):
    app, engine, context = build_app()
    yield app, engine, context
    context.pdf.closeDocument()
    engine.deleteLater()
    app.processEvents()


def test_qml_loads_with_tool_catalog(desktop):
    app, engine, context = desktop
    assert len(engine.rootObjects()) == 1
    assert context.catalog.rowCount() == 50
    assert context.form.toolId == "pdf.inspect"
    assert context.catalog.data(context.catalog.index(0, 0), Qt.UserRole + 1) == "pdf.inspect"
    assert context.view == "workbench"


def test_view_navigation_and_default_document_view(qtbot, sample_pdf: Path):
    app, engine, context = build_app(str(sample_pdf), None, None)
    qtbot.waitUntil(lambda: context.pdf.pageCount == 6, timeout=5000)
    assert context.view == "document"
    context.setView("tools")
    assert context.view == "tools"
    context.setView("not-a-view")
    assert context.view == "tools"
    context.pdf.closeDocument()
    engine.deleteLater()
    app.processEvents()


def test_selecting_tool_keeps_open_document_prefilled(qtbot, sample_pdf: Path):
    app, engine, context = build_app(str(sample_pdf), None, None)
    qtbot.waitUntil(lambda: context.pdf.pageCount == 6, timeout=5000)
    context.selectTool("pdf.rotate")
    assert context.form.fieldValue("source.path") == str(sample_pdf)
    assert context.form.fieldValue("output.directory") == str(sample_pdf.parent)
    context.selectTool("pdf.encrypt")
    assert context.form.fieldValue("source.path") == str(sample_pdf)
    context.pdf.closeDocument()
    engine.deleteLater()
    app.processEvents()


def test_recent_documents_tracks_open_file(qtbot, sample_pdf: Path):
    app, engine, context = build_app(str(sample_pdf), None, None)
    qtbot.waitUntil(lambda: context.pdf.pageCount == 6, timeout=5000)
    assert context.recent.count == 1
    row = context.recent.index(0, 0)
    assert context.recent.data(row, Qt.UserRole + 1) == str(sample_pdf)
    assert context.recent.data(row, Qt.UserRole + 2) == "M0 Synthetic Sample"
    assert context.recent.data(row, Qt.UserRole + 3) == str(sample_pdf.parent)
    context.pdf.closeDocument()
    engine.deleteLater()
    app.processEvents()


def test_native_reader_opens_document_and_prefills_form(qtbot, sample_pdf: Path):
    app, engine, context = build_app(str(sample_pdf), "pdf.rotate")
    qtbot.waitUntil(lambda: context.pdf.pageCount == 6, timeout=5000)
    assert context.pdf.title == "M0 Synthetic Sample"
    assert context.pdf.errorString == ""
    assert context.pdf.documentPath == str(sample_pdf)
    assert context.form.fieldValue("source.path") == str(sample_pdf)
    assert context.form.fieldValue("output.directory") == str(sample_pdf.parent)
    params = json.loads(context.form.paramsJson())
    assert params["angle"] == 90
    assert params["source"]["path"] == str(sample_pdf)
    context.pdf.closeDocument()
    engine.deleteLater()
    app.processEvents()


def test_form_generates_controls_for_every_tool(desktop):
    _, _, context = desktop
    for tool in context.catalog.tools:
        context.selectTool(tool.id)
        field_paths = {f.path for f in context.form.fields._fields}
        assert field_paths, f"no fields generated for {tool.id}"
        for scope, _ in _controls(tool.ui_schema):
            prop = scope.split("/properties/")[-1].split("/")[0]
            assert any(p == prop or p.startswith(prop + ".") for p in field_paths), (
                f"{tool.id}: missing control {scope}"
            )
        payload = json.loads(context.form.paramsJson())
        assert isinstance(payload, dict)


def test_gui_task_runner_invokes_tool_and_opens_output(qtbot, sample_pdf: Path, tmp_path: Path):
    app, engine, context = build_app(str(sample_pdf), "pdf.rotate")
    qtbot.waitUntil(lambda: context.pdf.pageCount == 6, timeout=5000)
    context.form.setField("output.directory", str(tmp_path))
    params = context.form.paramsJson()

    with qtbot.waitSignal(context.openFileRequested, timeout=8000) as blocker:
        task_id = context.runTool("pdf.rotate", params)
    assert task_id

    qtbot.waitUntil(lambda: context.tasks.tasks.data(context.tasks.tasks.index(0, 0), Qt.UserRole + 3) == "succeeded", timeout=8000)
    artifacts = json.loads(context.tasks.tasks.data(context.tasks.tasks.index(0, 0), Qt.UserRole + 6))
    assert len(artifacts) == 1
    output = Path(artifacts[0]["path"])
    assert output.is_file() and output.parent == tmp_path
    assert blocker.args[0] == str(output)
    context.pdf.closeDocument()
    engine.deleteLater()
    app.processEvents()


def test_gui_task_failure_is_reported(qtbot, sample_pdf: Path):
    app, engine, context = build_app(str(sample_pdf), "pdf.rotate")
    qtbot.waitUntil(lambda: context.pdf.pageCount == 6, timeout=5000)
    context.runTool("pdf.rotate", '{"angle": 45}')
    qtbot.waitUntil(lambda: context.tasks.tasks.data(context.tasks.tasks.index(0, 0), Qt.UserRole + 3) == "failed", timeout=8000)
    detail = context.tasks.tasks.data(context.tasks.tasks.index(0, 0), Qt.UserRole + 4)
    assert "INVALID_PARAMS" in detail
    context.pdf.closeDocument()
    engine.deleteLater()
    app.processEvents()


def _controls(node: dict) -> list[tuple[str, dict]]:
    result = []
    if not isinstance(node, dict):
        return result
    if node.get("type") == "Control" and "scope" in node:
        result.append((node["scope"], node.get("options") or {}))
    for key in ("elements", "panels"):
        for child in node.get(key, []) or []:
            result.extend(_controls(child))
    return result


def test_open_document_navigates_to_reader(qtbot, sample_pdf: Path):
    app, engine, context = build_app()
    assert context.openDocument(str(sample_pdf))
    assert context.view == "document"
    qtbot.waitUntil(lambda: context.pdf.pageCount == 6, timeout=5000)
    assert context.pdf.documentPath == str(sample_pdf)
    context.pdf.closeDocument()
    engine.deleteLater()
    app.processEvents()


def test_local_file_url_round_trip(desktop, tmp_path: Path):
    from PySide6.QtCore import QUrl

    _, _, context = desktop
    path = tmp_path / "folder with spaces" / "文档.pdf"
    url = context.localFileUrl(str(path))
    # QUrl.toLocalFile() returns forward slashes on Windows; compare paths, not raw strings.
    assert Path(QUrl(url).toLocalFile()).resolve() == path.resolve()
