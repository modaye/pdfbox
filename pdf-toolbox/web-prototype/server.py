"""Local bridge for the React UI prototype.

Exposes the existing Python execution kernel over a loopback HTTP/JSON API:
ToolRegistry -> JSON Schema + UI Schema -> React form -> ToolInvoker -> TaskRecord.
No PDF engine, policy, transaction or tool implementation is duplicated here.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import struct
import sys
import tempfile
import threading
import time
import uuid
import zlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from pdf_toolbox.application.invoker import build_default_invoker  # noqa: E402
from pdf_toolbox.domain.errors import ToolError  # noqa: E402

DIST = Path(__file__).resolve().parent / "dist"
DEFAULT_OUTPUT = Path(tempfile.gettempdir()) / "pdfbox-web-prototype"

INVOKER = build_default_invoker()
REGISTRY = INVOKER.registry
EXECUTOR = ThreadPoolExecutor(max_workers=4)
TASKS: dict[str, dict[str, Any]] = {}
LOCK = threading.Lock()


# User-facing toolbox sections (not the internal interaction template names).
TOOL_GROUPS: list[tuple[str, str, str]] = [
    ("split_merge", "拆分与合并", "按页数、范围、书签或文件大小重组文档"),
    ("pages", "页面整理", "旋转、裁剪、重排、插入、拼接与拼版"),
    ("convert", "格式转换", "PDF、图片、文本与附件之间的转换"),
    ("content", "内容与标记", "水印、页码、文字、表单与元数据"),
    ("optimize", "压缩优化", "按用途减小体积，保持清晰与结构"),
    ("security", "安全检查", "加密解密、清理去痕与敏感信息校验"),
    ("inspect", "检查与报告", "文档信息、结构、字体与完整性报告"),
]

GROUP_OF: dict[str, str] = {
    # 拆分与合并
    "pdf.split": "split_merge",
    "pdf.merge": "split_merge",
    "pdf.split_fixed": "split_merge",
    "pdf.split_odd_even": "split_merge",
    "pdf.split_bookmarks": "split_merge",
    "pdf.split_size": "split_merge",
    # 页面整理
    "pdf.extract": "pages",
    "pdf.delete_pages": "pages",
    "pdf.insert": "pages",
    "pdf.rotate": "pages",
    "pdf.duplicate_pages": "pages",
    "pdf.reorder": "pages",
    "pdf.crop": "pages",
    "pdf.resize": "pages",
    "pdf.nup": "pages",
    "pdf.interleave": "pages",
    "pdf.booklet": "pages",
    "pdf.stitch": "pages",
    "pdf.replace_pages": "pages",
    "pdf.filter_pages": "pages",
    "pdf.remove_blank_pages": "pages",
    # 格式转换
    "pdf.extract_text": "convert",
    "pdf.to_images": "convert",
    "pdf.from_images": "convert",
    "pdf.extract_images": "convert",
    "pdf.extract_attachments": "convert",
    "pdf.to_tiff": "convert",
    "pdf.cover_image": "convert",
    # 内容与标记
    "pdf.watermark": "content",
    "pdf.add_page_numbers": "content",
    "pdf.add_text": "content",
    "pdf.add_image": "content",
    "pdf.header_footer": "content",
    "pdf.bates": "content",
    "pdf.fill_form": "content",
    "pdf.flatten_form": "content",
    "pdf.set_metadata": "content",
    "pdf.add_attachments": "content",
    # 压缩优化
    "pdf.compress_lossless": "optimize",
    "pdf.compress_lossy": "optimize",
    "pdf.compress_preset": "optimize",
    # 安全检查
    "pdf.encrypt": "security",
    "pdf.decrypt": "security",
    "pdf.sanitize": "security",
    "pdf.scan_sensitive": "security",
    "pdf.hash": "security",
    # 检查与报告
    "pdf.inspect": "inspect",
    "pdf.validate_structure": "inspect",
    "pdf.structure_report": "inspect",
    "pdf.list_fonts": "inspect",
}

GROUP_TITLES = {key: title for key, title, _ in TOOL_GROUPS}


def _category(tool: Any) -> str:
    return GROUP_OF.get(tool.id, "pages")


def _tool_brief(tool: Any) -> dict[str, Any]:
    group = _category(tool)
    return {
        "id": tool.id,
        "title": tool.title,
        "description": tool.description,
        "category": group,
        "group": group,
        "group_title": GROUP_TITLES[group],
        "risk": tool.policy.risk_level,
        "template": tool.interaction.template,
        "catalog_refs": list(tool.catalog_refs),
        "output_kind": tool.output_kind,
    }


def _group_list() -> list[dict[str, Any]]:
    tools = REGISTRY.list()
    return [
        {
            "key": key,
            "title": title,
            "subtitle": subtitle,
            "count": sum(1 for t in tools if _category(t) == key),
        }
        for key, title, subtitle in TOOL_GROUPS
    ]


def _tool_detail(tool_id: str) -> dict[str, Any] | None:
    try:
        definition = REGISTRY.get(tool_id)
    except Exception:
        return None
    schema = definition.json_schema()
    ui_schema = dict(definition.ui_schema)
    # Imported lazily: PySide6's shibokensupport conflicts with pydantic if loaded first.
    from pdf_toolbox.desktop.bridge.form_state import build_fields

    fields = [
        {
            "path": f.path,
            "label": f.label,
            "widget": f.widget,
            "required": f.required,
            "description": f.description,
            "choices": f.choices,
            "value": f.value,
            "fieldType": f.field_type,
        }
        for f in build_fields(schema, ui_schema)
    ]
    return {
        "tool": _tool_brief(definition),
        "fields": fields,
        "schema": schema,
        "ui_schema": ui_schema,
    }


def _normalize_params(tool_id: str, params: dict[str, Any]) -> dict[str, Any]:
    """Fill the prototype output directory when the tool declares an output policy."""
    definition = REGISTRY.get(tool_id)
    if "output" not in definition.json_schema().get("properties", {}):
        return params
    out = params.get("output")
    if not isinstance(out, dict):
        out = {}
    if not out.get("directory"):
        DEFAULT_OUTPUT.mkdir(parents=True, exist_ok=True)
        out["directory"] = str(DEFAULT_OUTPUT)
        out.setdefault("conflict", "auto_rename")
    Path(str(out["directory"])).mkdir(parents=True, exist_ok=True)
    params["output"] = out
    return params


def _submit(tool_id: str, params: dict[str, Any]) -> str:
    params = _normalize_params(tool_id, params)
    task_id = uuid.uuid4().hex[:12]
    record = {
        "id": task_id,
        "tool_id": tool_id,
        "status": "running",
        "detail": "",
        "artifacts": [],
        "payload": {},
        "error": None,
        "started": time.time(),
        "finished": None,
    }
    with LOCK:
        TASKS[task_id] = record

    def work() -> None:
        try:
            result = INVOKER.invoke(tool_id, params, caller="gui")
            artifact_items = []
            for artifact in result.artifacts:
                item = {"name": Path(artifact.path).name, "path": str(artifact.path)}
                try:
                    item["size"] = Path(artifact.path).stat().st_size
                except OSError:
                    item["size"] = 0
                artifact_items.append(item)
            record["status"] = "succeeded"
            record["artifacts"] = artifact_items
            record["payload"] = result.payload
            record["detail"] = (
                f"已生成 {len(artifact_items)} 个文件"
                if artifact_items
                else "处理完成"
            )
        except ToolError as exc:
            record["status"] = "failed"
            record["error"] = {"code": exc.code.value if hasattr(exc.code, "value") else str(exc.code),
                               "message": str(exc)}
            record["detail"] = str(exc)
        except Exception as exc:  # pragma: no cover - defensive bridge boundary
            record["status"] = "failed"
            record["error"] = {"code": "INTERNAL", "message": str(exc)}
            record["detail"] = str(exc)
        finally:
            record["finished"] = time.time()

    EXECUTOR.submit(work)
    return task_id


def _png_from_bgr(width: int, height: int, stride: int, data: bytes) -> bytes:
    """Encode a pypdfium2 BGR bitmap as PNG using only the standard library."""
    scanlines = []
    for y in range(height):
        row = data[y * stride : y * stride + width * 3]
        rgb = bytearray(width * 3)
        rgb[0::3] = row[2::3]
        rgb[1::3] = row[1::3]
        rgb[2::3] = row[0::3]
        scanlines.append(b"\x00" + bytes(rgb))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + tag
            + payload
            + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(b"".join(scanlines), 6))
        + chunk(b"IEND", b"")
    )


def _preview(path: Path, page: int = 0) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(str(path))
    data = path.read_bytes()
    info: dict[str, Any] = {
        "name": path.name,
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    if path.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium

        doc = pdfium.PdfDocument(str(path))
        info["page_count"] = len(doc)
        idx = max(0, min(len(doc) - 1, page))
        bitmap = doc[idx].render(scale=1.25)
        png = _png_from_bgr(bitmap.width, bitmap.height, bitmap.stride, bytes(bitmap.buffer))
        info["image"] = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
        info["preview_page"] = idx + 1
    return info


def _pages(path: Path) -> dict[str, Any]:
    """Lightweight page geometry used by the visual page picker."""
    if not path.is_file():
        raise FileNotFoundError(str(path))
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(str(path))
    pages = []
    for idx in range(len(doc)):
        page = doc[idx]
        pages.append({
            "index": idx + 1,
            "width": round(page.get_width(), 1),
            "height": round(page.get_height(), 1),
            "rotation": page.get_rotation(),
        })
    return {"name": path.name, "page_count": len(doc), "pages": pages}


def _thumbnails(path: Path, pages: list[int] | None = None, size: int = 96) -> dict[str, Any]:
    """Render small PDFium PNG thumbnails for visual page selection."""
    if not path.is_file():
        raise FileNotFoundError(str(path))
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(str(path))
    count = len(doc)
    size = max(48, min(180, int(size)))
    if pages is None:
        indices = list(range(min(count, 24)))
    else:
        indices = sorted({max(0, min(count - 1, int(p) - 1)) for p in pages})[:36]
    items = []
    for idx in indices:
        page = doc[idx]
        scale = size / max(page.get_width(), page.get_height(), 1.0)
        bitmap = page.render(scale=max(0.15, min(3.0, scale)))
        png = _png_from_bgr(bitmap.width, bitmap.height, bitmap.stride, bytes(bitmap.buffer))
        items.append({
            "page": idx + 1,
            "image": "data:image/png;base64," + base64.b64encode(png).decode("ascii"),
        })
    return {"page_count": count, "thumbs": items}


def _pick_dialog(body: dict[str, Any]) -> dict[str, Any]:
    import tkinter as tk
    from tkinter import filedialog

    kind = body.get("kind", "file")
    title = body.get("title", "选择文件")
    file_filter = body.get("filter", "pdf")
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        patterns = {
            "pdf": [("PDF 文件", "*.pdf"), ("所有文件", "*.*")],
            "images": [("图片文件", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff")],
            "all": [("所有文件", "*.*")],
        }.get(file_filter, [("所有文件", "*.*")])
        if kind == "directory":
            chosen = filedialog.askdirectory(title=title)
            return {"path": chosen or ""}
        if kind == "files":
            chosen = filedialog.askopenfilenames(title=title, filetypes=patterns)
            return {"paths": list(chosen)}
        chosen = filedialog.askopenfilename(title=title, filetypes=patterns)
        return {"path": chosen or ""}
    finally:
        root.destroy()


class Handler(BaseHTTPRequestHandler):
    server_version = "PDFToolboxWebBridge/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        if os.environ.get("PDFBOX_WEB_VERBOSE"):
            super().log_message(fmt, *args)

    def _send(self, status: int, payload: Any, content_type: str = "application/json; charset=utf-8") -> None:
        if isinstance(payload, (dict, list)):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        elif isinstance(payload, str):
            raw = payload.encode("utf-8")
        else:
            raw = payload
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return {}
        try:
            value = json.loads(self.rfile.read(length).decode("utf-8"))
            return value if isinstance(value, dict) else {}
        except (ValueError, UnicodeDecodeError):
            return {}

    def _static(self, path: str) -> None:
        rel = path.lstrip("/") or "index.html"
        target = (DIST / rel).resolve()
        if not target.is_relative_to(DIST.resolve()) or not target.is_file():
            index = DIST / "index.html"
            if not index.is_file():
                self._send(404, {"error": "frontend not built; run npm run build"})
                return
            target = index
        ext = target.suffix.lower()
        mime = {
            ".html": "text/html; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".svg": "image/svg+xml",
            ".png": "image/png",
            ".woff2": "font/woff2",
        }.get(ext, "application/octet-stream")
        self._send(200, target.read_bytes(), mime)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if path == "/api/health":
                DEFAULT_OUTPUT.mkdir(parents=True, exist_ok=True)
                self._send(200, {
                    "ok": True,
                    "tools": len(REGISTRY.list()),
                    "default_output": str(DEFAULT_OUTPUT),
                })
            elif path == "/api/groups":
                self._send(200, {"groups": _group_list()})
            elif path == "/api/tools":
                self._send(200, {"tools": [_tool_brief(t) for t in REGISTRY.list()]})
            elif path.startswith("/api/tools/"):
                detail = _tool_detail(path[len("/api/tools/"):])
                self._send(200, detail) if detail else self._send(404, {"error": "tool not found"})
            elif path == "/api/tasks":
                with LOCK:
                    items = sorted(TASKS.values(), key=lambda r: r["started"], reverse=True)[:50]
                self._send(200, {"tasks": items})
            elif path.startswith("/api/tasks/"):
                with LOCK:
                    record = TASKS.get(path[len("/api/tasks/"):])
                self._send(200, record) if record else self._send(404, {"error": "task not found"})
            elif path.startswith("/api/pages"):
                params = dict(p.split("=", 1) for p in parsed.query.split("&") if "=" in p)
                self._send(200, _pages(Path(unquote(params.get("path", "")))))
            elif path.startswith("/api/preview"):
                params = dict(p.split("=", 1) for p in parsed.query.split("&") if "=" in p)
                target = Path(unquote(params.get("path", "")))
                page = int(params.get("page", "0"))
                self._send(200, _preview(target, page))
            elif path.startswith("/api/"):
                self._send(404, {"error": "unknown endpoint"})
            else:
                self._static(path)
        except Exception as exc:
            self._send(500, {"error": str(exc)})

    def do_POST(self) -> None:
        path = unquote(urlparse(self.path).path)
        body = self._body()
        try:
            if path == "/api/run":
                tool_id = str(body.get("tool_id", ""))
                params = dict(body.get("params") or {})
                self._send(200, {"task_id": _submit(tool_id, params)})
            elif path == "/api/pick":
                self._send(200, _pick_dialog(body))
            elif path == "/api/open":
                target = Path(str(body.get("path", "")))
                if not target.is_file():
                    self._send(404, {"error": "file not found"})
                else:
                    os.startfile(str(target))  # type: ignore[attr-defined]
                    self._send(200, {"ok": True})
            elif path == "/api/preview":
                target = Path(str(body.get("path", "")))
                self._send(200, _preview(target, int(body.get("page", 0))))
            elif path == "/api/thumbnails":
                target = Path(str(body.get("path", "")))
                pages = body.get("pages")
                self._send(200, _thumbnails(
                    target,
                    [int(p) for p in pages] if isinstance(pages, list) else None,
                    int(body.get("size", 96)),
                ))
            else:
                self._send(404, {"error": "unknown endpoint"})
        except Exception as exc:
            self._send(500, {"error": str(exc)})


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    unmapped = [t.id for t in REGISTRY.list() if t.id not in GROUP_OF]
    if unmapped:
        raise RuntimeError(f"toolbox groups missing mapping for: {', '.join(unmapped)}")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    port = server.server_address[1]
    # Structured handshake line read by the Tauri desktop shell.
    print(f"PDFBOX_WEB_BRIDGE_URL http://127.0.0.1:{port}", flush=True)
    print(f"PDF Toolbox web bridge listening on http://127.0.0.1:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
