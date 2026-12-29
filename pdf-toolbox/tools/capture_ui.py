"""Capture real-window screenshots of the desktop shell for visual review.

Usage:
    python tools/capture_ui.py <output_dir> [--pdf PATH]
"""
from __future__ import annotations

import argparse
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QEventLoop, QTimer, Qt

from pdf_toolbox.desktop.main import build_app


def settle(app, ms: int = 500) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir")
    parser.add_argument("--pdf", default="corpus/mini/synthetic_6p.pdf")
    args = parser.parse_args()

    out = Path(args.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    pdf = Path(args.pdf).resolve()
    if not pdf.is_file():
        print(f"missing sample pdf: {pdf}")
        return 1

    app, engine, context = build_app(str(pdf), None, "workbench")
    win = engine.rootObjects()[0]
    win.show()
    win.raise_()
    win.requestActivate()
    settle(app, 1000)

    def grab(name: str) -> None:
        settle(app, 500)
        image = win.grabWindow()
        target = out / name
        image.save(str(target))
        print(f"saved {target} ({image.width()}x{image.height()})")

    grab("01_workbench.png")

    context.setView("document")
    grab("02_document.png")

    context.selectTool("pdf.rotate")
    context.setView("tools")
    grab("03_tools.png")

    # Run one real task through the GUI runner so the task views show data.
    context.form.setField("output.directory", tempfile.mkdtemp(prefix="pdf-toolbox-shot-"))
    task_id = context.runTool("pdf.rotate", context.form.paramsJson())
    print("task", task_id)
    deadline = time.time() + 10
    while time.time() < deadline:
        settle(app, 200)
        if context.tasks.tasks.count > 0:
            status = context.tasks.tasks.data(
                context.tasks.tasks.index(0, 0), Qt.ItemDataRole.UserRole + 3
            )
            if status in ("succeeded", "failed"):
                break

    context.setView("tasks")
    grab("04_tasks.png")

    context.setView("batch")
    grab("05_batch.png")

    context.setView("workbench")
    grab("06_workbench_after_task.png")

    from PySide6.QtCore import QMetaObject, QObject

    drawer = win.findChild(QObject, "taskDrawer")
    if drawer is not None:
        QMetaObject.invokeMethod(drawer, "open")
        grab("07_task_drawer.png")
        QMetaObject.invokeMethod(drawer, "close")

    win.close()
    engine.deleteLater()
    app.processEvents()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
