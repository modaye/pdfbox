"""Launch the PySide6 + QML desktop UI.

Usage:
    python -m pdf_toolbox.desktop.main [--pdf PATH] [--tool pdf.split]
    python -m pdf_toolbox.desktop.main --offline-check   # headless load check
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

QML_DIR = Path(__file__).resolve().parent / "qml"


def build_app(pdf_path: str | None = None, tool_id: str | None = None, view: str | None = None):
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuickControls2 import QQuickStyle

    # Material is the cross-platform design baseline; override only for experiments.
    QQuickStyle.setStyle(os.environ.get("PDF_TOOLBOX_UI_STYLE", "Material"))

    from pdf_toolbox.application.invoker import build_default_invoker
    from pdf_toolbox.application.registry import ToolRegistry
    from pdf_toolbox.desktop.bridge.app_context import AppContext

    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    invoker = build_default_invoker()
    registry: ToolRegistry = invoker.registry
    context = AppContext(registry, invoker)
    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML_DIR))
    engine.rootContext().setContextProperty("app", context)
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "main.qml")))
    if not engine.rootObjects():
        raise RuntimeError("failed to load QML: " + str(QML_DIR / "main.qml"))

    if tool_id:
        context.selectTool(tool_id)
    else:
        first = context.catalog.tools[0]
        context.selectTool(first.id)
    if pdf_path:
        context.openPdf(pdf_path)
    target_view = view or ("document" if pdf_path else "workbench")
    context.setView(target_view)
    return app, engine, context


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PDF Toolbox desktop UI")
    parser.add_argument("--pdf", default=None, help="PDF to open on startup")
    parser.add_argument("--tool", default=None, help="Tool ID to preselect")
    parser.add_argument(
        "--view",
        default=None,
        choices=["workbench", "document", "tools", "batch", "tasks"],
        help="Initial workspace view",
    )
    parser.add_argument("--offline-check", action="store_true", help="Load QML headless and exit")
    args = parser.parse_args(argv)
    app, engine, context = build_app(args.pdf, args.tool, args.view)
    if args.offline_check:
        print(f"QML loaded; tools={len(context.catalog.tools)}; pdf={context.pdf.documentPath}")
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
