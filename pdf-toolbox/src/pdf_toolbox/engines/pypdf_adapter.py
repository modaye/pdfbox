"""pypdf adapter for inspection and lossless page-structure operations.

Engine-specific objects (PdfReader, PdfWriter) never leave this module.
Output verification uses pypdfium2, an independent parser/renderer.
"""
from __future__ import annotations

import importlib.metadata
import io
from pathlib import Path
from typing import Any, Mapping

import pypdf
import pypdfium2 as pdfium

from pdf_toolbox.domain.documents import DocumentProfile, Evidence
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.units import mm_to_pt
from pdf_toolbox.engines.contracts import (
    EngineCapabilities,
    ExecutionPlan,
    ProbeRequest,
)
from pdf_toolbox.execution.context import TaskContext

try:
    PYPDF_VERSION = importlib.metadata.version("pypdf")
except importlib.metadata.PackageNotFoundError:
    PYPDF_VERSION = "unknown"

OPERATIONS = frozenset(
    {
        "inspect", "split_pages", "select_pages", "merge_documents", "rotate_pages",
        "extract_text", "compress_lossless", "validate_structure",
        "encrypt", "decrypt", "fill_form", "flatten_form",
        "reorder_pages", "crop_pages", "resize_pages", "nup",
        "split_fixed", "split_odd_even", "split_bookmarks", "split_size",
        "interleave", "set_metadata", "to_images", "from_images",
        "watermark", "add_page_numbers", "add_text", "add_image", "compress_lossy",
        "booklet", "bates", "remove_blank_pages", "filter_pages", "scan_sensitive",
        "compress_preset", "extract_images", "sanitize",
        "stitch", "replace_pages", "extract_attachments", "add_attachments", "list_fonts",
        "header_footer", "to_tiff", "structure_report", "hash", "cover_image",
    }
)

_QT_APP = None


def _ensure_qt_app():
    """QPainter/QPdfWriter need a QGuiApplication; reuse an existing one if present."""
    global _QT_APP
    import os
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication

    # The offscreen/minimal platform plugins ship no fonts; point the basic font
    # database at the OS font directory so QPainter text (watermark/page numbers)
    # actually renders when running headless.
    platform = os.environ.get("QT_QPA_PLATFORM", "").split(":")[0].lower()
    if platform in {"offscreen", "minimal"} and not os.environ.get("QT_QPA_FONTDIR"):
        for candidate in (
            Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
            Path("/usr/share/fonts"),
            Path("/System/Library/Fonts"),
        ):
            if candidate.is_dir():
                os.environ["QT_QPA_FONTDIR"] = str(candidate)
                break
    app = QGuiApplication.instance()
    if app is None:
        app = QGuiApplication([])
        _QT_APP = app
    return app


def _safe_filename_part(text: str, fallback: str = "bookmark", max_length: int = 40) -> str:
    cleaned = "".join("_" if ch in '\\/:*?"<>|' else ch for ch in str(text)).strip()
    cleaned = "_".join(cleaned.split())
    return cleaned[:max_length].rstrip("._ ") or fallback


def _fit_transform(page, box_w: float, box_h: float, fit: str = "contain", offset_x: float = 0.0, offset_y: float = 0.0):
    """Map a source page (including its /Rotate) into a target box.

    pypdf Transformation calls compose in order: each call is applied after the
    previous one, so the returned chain translates origin -> rotates -> scales
    -> centres inside the target box.
    """
    rotation = int(page.get("/Rotate", 0)) % 360
    mb = page.mediabox
    left, bottom = float(mb.left), float(mb.bottom)
    sw, sh = float(mb.width), float(mb.height)
    eff_w, eff_h = (sh, sw) if rotation in (90, 270) else (sw, sh)
    if fit == "stretch":
        sx, sy = box_w / eff_w, box_h / eff_h
    else:
        sx = sy = min(box_w / eff_w, box_h / eff_h)
    tx = offset_x + (box_w - eff_w * sx) / 2.0
    ty = offset_y + (box_h - eff_h * sy) / 2.0
    transform = pypdf.Transformation().translate(-left, -bottom)
    if rotation == 90:
        transform = transform.rotate(-90).translate(0, sw)
    elif rotation == 180:
        transform = transform.rotate(180).translate(sw, sh)
    elif rotation == 270:
        transform = transform.rotate(90).translate(sh, 0)
    return transform.scale(sx, sy).translate(tx, ty)


def _make_overlay(path: Path, width_pt: float, height_pt: float, draw_fn) -> None:
    """Render one overlay page (same size as the target page) with Qt at 72 dpi."""
    from PySide6.QtCore import QMarginsF, QSizeF
    from PySide6.QtGui import QPageLayout, QPageSize, QPainter, QPdfWriter

    _ensure_qt_app()
    writer = QPdfWriter(str(path))
    writer.setResolution(72)
    writer.setPageSize(QPageSize(QSizeF(width_pt, height_pt), QPageSize.Unit.Point, "Custom"))
    writer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Point)
    painter = QPainter(writer)
    if not painter.isActive():
        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unable to start overlay painter")
    try:
        draw_fn(painter, float(width_pt), float(height_pt))
    finally:
        painter.end()


def _content_font(size_px: int, bold: bool = False):
    from PySide6.QtGui import QFont

    font = QFont()
    font.setFamilies(["Microsoft YaHei", "Segoe UI", "Noto Sans CJK SC", "sans-serif"])
    font.setPixelSize(int(size_px))
    font.setBold(bold)
    return font


def _draw_margin_text(
    painter, disp_w: float, disp_h: float, position: str, margin: float, label: str, font, color
) -> None:
    """Draw a single-line label at one of the six margin positions (display space)."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QFontMetricsF

    painter.setFont(font)
    painter.setPen(color)
    metrics = QFontMetricsF(font)
    line_h = metrics.height()
    box_w = disp_w - 2 * margin
    top = position.startswith("top")
    y0 = -disp_h / 2.0 + margin if top else disp_h / 2.0 - margin - line_h
    flags = Qt.AlignmentFlag.AlignVCenter
    if position.endswith("left"):
        flags |= Qt.AlignmentFlag.AlignLeft
    elif position.endswith("right"):
        flags |= Qt.AlignmentFlag.AlignRight
    else:
        flags |= Qt.AlignmentFlag.AlignHCenter
    painter.drawText(QRectF(-disp_w / 2.0 + margin, y0, box_w, line_h), int(flags), label)


def _optimize_lossless(reader, staging: Path, filename: str) -> dict[str, Any]:
    """Deduplicate objects and flate-encode raw streams without touching page content."""
    from pypdf.generic import ArrayObject, IndirectObject

    writer = pypdf.PdfWriter(clone_from=reader)
    writer.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)

    def _flate(obj) -> None:
        if isinstance(obj, IndirectObject):
            obj = obj.get_object()
        if hasattr(obj, "flate_encode") and obj.get("/Filter") is None:
            obj.flate_encode()

    for page in writer.pages:
        contents = page.get("/Contents")
        if isinstance(contents, ArrayObject):
            for item in contents:
                _flate(item)
        elif contents is not None:
            _flate(contents)
    return PypdfAdapter._write_staged(writer, staging, filename)


def _rasterize_lossy(source: str, staging: Path, filename: str, dpi: int, quality: int, grayscale: bool, context):
    """Rasterize every page at ``dpi``, JPEG-encode it and repack into a fresh PDF."""
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QImage
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject

    _ensure_qt_app()
    scale = dpi / 72.0
    reader = PypdfAdapter._open(source)
    writer = pypdf.PdfWriter()
    PypdfAdapter._copy_metadata(writer, reader)
    doc = pdfium.PdfDocument(source)
    total = len(doc)
    try:
        for index in range(total):
            if context.is_cancelled():
                raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
            page = doc[index]
            bitmap = page.render(scale=scale)
            width_px, height_px = bitmap.width, bitmap.height
            image = QImage(
                bytes(bitmap.buffer),
                width_px,
                height_px,
                bitmap.stride,
                QImage.Format.Format_BGR888,
            ).copy()
            page.close()
            if grayscale:
                image = image.convertToFormat(QImage.Format.Format_Grayscale8)
            else:
                image = image.convertToFormat(QImage.Format.Format_RGB888)
            buffer = QBuffer()
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            if not image.save(buffer, "JPEG", quality):
                raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unable to encode page as JPEG")
            jpeg = bytes(buffer.data())
            buffer.close()
            w_pt = round(width_px * 72.0 / dpi, 2)
            h_pt = round(height_px * 72.0 / dpi, 2)
            new_page = writer.add_blank_page(width=w_pt, height=h_pt)
            stream = DecodedStreamObject()
            stream.set_data(jpeg)
            stream[NameObject("/Type")] = NameObject("/XObject")
            stream[NameObject("/Subtype")] = NameObject("/Image")
            stream[NameObject("/Width")] = NumberObject(width_px)
            stream[NameObject("/Height")] = NumberObject(height_px)
            stream[NameObject("/ColorSpace")] = NameObject(
                "/DeviceGray" if grayscale else "/DeviceRGB"
            )
            stream[NameObject("/BitsPerComponent")] = NumberObject(8)
            stream[NameObject("/Filter")] = NameObject("/DCTDecode")
            image_ref = writer._add_object(stream)
            new_page[NameObject("/Resources")] = DictionaryObject(
                {
                    NameObject("/XObject"): DictionaryObject(
                        {NameObject("/Im0"): image_ref}
                    )
                }
            )
            content = DecodedStreamObject()
            content.set_data(f"q {w_pt} 0 0 {h_pt} 0 0 cm /Im0 Do Q".encode("ascii"))
            new_page[NameObject("/Contents")] = writer._add_object(content)
            context.report_progress("compress_lossy", index + 1, total)
    finally:
        doc.close()
    staged = PypdfAdapter._write_staged(writer, staging, filename)
    return staged, total


def _export_pdf_image(obj, width: int, height: int):
    """Return (extension, bytes) for one image XObject, or None when unsupported."""
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QImage

    try:
        raw_filter = obj.get("/Filter")
        if raw_filter is None:
            filters: list[str] = []
        elif isinstance(raw_filter, list):
            filters = [str(f) for f in raw_filter]
        else:
            filters = [str(raw_filter)]
        raw = bytes(obj._data)
        if filters == ["/DCTDecode"] or (filters and filters[0] == "/DCTDecode" and len(filters) == 1):
            if raw[:2] == b"\xff\xd8":
                return "jpg", raw
        if filters == ["/JPXDecode"]:
            return "jp2", raw
        if raw[:8] == b"\x89PNG\r\n\x1a\n":
            return "png", raw
        if raw[:2] == b"\xff\xd8":
            return "jpg", raw
        decodable = {"/FlateDecode", "/ASCIIHexDecode", "/ASCII85Decode", "/LZWDecode", "/RunLengthDecode"}
        if any(f not in decodable for f in filters):
            return None
        data = obj.get_data()
        color_space = obj.get("/ColorSpace")
        cs_name = None
        if isinstance(color_space, list) and color_space:
            head = str(color_space[0])
            if head == "/ICCBased" and len(color_space) > 1:
                icc = color_space[1]
                icc = icc.get_object() if hasattr(icc, "get_object") else icc
                components = int(icc.get("/N", 3)) if isinstance(icc, dict) else 3
                cs_name = {1: "/DeviceGray", 3: "/DeviceRGB"}.get(components)
            else:
                cs_name = head
        elif color_space is not None:
            cs_name = str(color_space)
        else:
            cs_name = "/DeviceRGB"
        bpc = int(obj.get("/BitsPerComponent", 8) or 8)
        if bpc != 8:
            return None
        if cs_name in ("/DeviceRGB", "/CalRGB"):
            fmt, channels = QImage.Format.Format_RGB888, 3
        elif cs_name == "/DeviceGray":
            fmt, channels = QImage.Format.Format_Grayscale8, 1
        else:
            return None
        if len(data) < width * height * channels:
            return None
        image = QImage(data, width, height, width * channels, fmt)
        if image.isNull():
            return None
        image = image.copy()
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        if not image.save(buf, "PNG"):
            return None
        buf.close()
        return "png", bytes(ba)
    except Exception:
        return None


PERMISSION_MAP = {
    "print": "PRINT",
    "modify": "MODIFY",
    "extract": "EXTRACT",
    "annotate": "ADD_OR_MODIFY",
    "fill_forms": "FILL_FORM_FIELDS",
    "accessibility": "EXTRACT_TEXT_AND_GRAPHICS",
    "assemble": "ASSEMBLE_DOC",
    "print_high_res": "PRINT_TO_REPRESENTATION",
}


def _qimage_to_tiff_raw(image):
    """Return (width, height, packed RGB/Gray bytes, is_grayscale) for TIFF writing."""
    from PySide6.QtGui import QImage

    gray = image.format() == QImage.Format.Format_Grayscale8
    target = QImage.Format.Format_Grayscale8 if gray else QImage.Format.Format_RGB888
    if image.format() != target:
        image = image.convertToFormat(target)
    channels = 1 if gray else 3
    stride = image.bytesPerLine()
    row_len = image.width() * channels
    bits = bytes(image.constBits())
    raw = b"".join(bits[y * stride : y * stride + row_len] for y in range(image.height()))
    return image.width(), image.height(), raw, gray


def _write_multipage_tiff(
    path: Path,
    frames: list[tuple[int, int, bytes, bool]],
    dpi: int,
    compression: str = "none",
) -> None:
    """Write a baseline little-endian multi-page TIFF (uncompressed or Adobe Deflate)."""
    import struct
    import zlib

    if not frames:
        raise ToolError(ErrorCode.INVALID_PARAMS, "no frames to write")
    tag_count = 12
    ifd_size = 2 + 12 * tag_count + 4
    extra_offset = 8 + ifd_size * len(frames)
    rational_offset = extra_offset
    cursor = extra_offset + 8
    encoded = [zlib.compress(raw) if compression == "deflate" else raw for _w, _h, raw, _g in frames]
    strip_offsets, strip_lengths = [], []
    for data in encoded:
        strip_offsets.append(cursor)
        strip_lengths.append(len(data))
        cursor += len(data)

    out = bytearray(b"II" + struct.pack("<HI", 42, 8))
    for idx, (width, height, _raw, gray) in enumerate(frames):
        next_ifd = 8 + ifd_size * (idx + 1) if idx + 1 < len(frames) else 0
        entries = [
            (256, 4, 1, width),
            (257, 4, 1, height),
            (258, 3, 1, 8),
            (259, 3, 1, 8 if compression == "deflate" else 1),
            (262, 3, 1, 1 if gray else 2),
            (273, 4, 1, strip_offsets[idx]),
            (277, 3, 1, 1 if gray else 3),
            (278, 4, 1, height),
            (279, 4, 1, strip_lengths[idx]),
            (282, 5, 1, rational_offset),
            (283, 5, 1, rational_offset),
            (296, 3, 1, 2),
        ]
        out += struct.pack("<H", len(entries))
        for tag, typ, count, value in entries:
            payload = struct.pack("<HH", value, 0) if typ == 3 else struct.pack("<I", value)
            out += struct.pack("<HHI", tag, typ, count) + payload
        out += struct.pack("<I", next_ifd)
    out += struct.pack("<II", dpi, 1)
    for data in encoded:
        out += data
    path.write_bytes(bytes(out))


def _collect_font_info(reader) -> list[dict[str, Any]]:
    """Aggregate fonts across pages with /FontFile* embedding detection."""
    fonts: dict[str, dict[str, Any]] = {}
    for page_no, page in enumerate(reader.pages, start=1):
        resources = page.get("/Resources")
        if resources is None:
            continue
        resources = resources.get_object() if hasattr(resources, "get_object") else resources
        if not isinstance(resources, dict):
            continue
        font_dict = resources.get("/Font")
        if font_dict is None:
            continue
        font_dict = font_dict.get_object() if hasattr(font_dict, "get_object") else font_dict
        if not isinstance(font_dict, dict):
            continue
        for _key, fref in font_dict.items():
            fobj = fref.get_object() if hasattr(fref, "get_object") else fref
            if not isinstance(fobj, dict):
                continue
            base_font = str(fobj.get("/BaseFont", "unknown")).lstrip("/")
            subtype = str(fobj.get("/Subtype", "unknown")).lstrip("/")
            descriptor = fobj.get("/FontDescriptor")
            if subtype == "Type0" and descriptor is None:
                descendants = fobj.get("/DescendantFonts")
                if descendants is not None:
                    dlist = descendants.get_object() if hasattr(descendants, "get_object") else descendants
                    if isinstance(dlist, list) and dlist:
                        d0 = dlist[0].get_object() if hasattr(dlist[0], "get_object") else dlist[0]
                        if isinstance(d0, dict):
                            descriptor = d0.get("/FontDescriptor")
            desc = None
            if descriptor is not None:
                desc = descriptor.get_object() if hasattr(descriptor, "get_object") else descriptor
            embedded = bool(
                isinstance(desc, dict)
                and any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3"))
            )
            key = f"{base_font}|{subtype}|{embedded}"
            entry = fonts.get(key)
            if entry is None:
                entry = {"base_font": base_font, "subtype": subtype, "embedded": embedded, "pages": []}
                fonts[key] = entry
            if page_no not in entry["pages"]:
                entry["pages"].append(page_no)
    return sorted(fonts.values(), key=lambda f: (f["base_font"], f["subtype"]))


class PypdfAdapter:
    engine_id = "pypdf"
    engine_version = PYPDF_VERSION

    def get_capabilities(self) -> EngineCapabilities:
        return EngineCapabilities(
            engine_id=self.engine_id,
            engine_version=self.engine_version,
            operations=OPERATIONS,
            platforms=frozenset({"Windows", "Linux", "Darwin"}),
            preservation={
                "bookmarks": "best_effort",
                "forms": "best_effort",
                "signatures": "invalidated",
                "attachments": "best_effort",
                "metadata": "best_effort",
                "page_content": "guaranteed",
            },
            license_policy_id="TierA-BSD-3-Clause",
        )

    def probe(self, request: ProbeRequest) -> DocumentProfile:
        try:
            reader = pypdf.PdfReader(request.path, strict=False)
        except pypdf.errors.PdfReadError as exc:
            raise ToolError(ErrorCode.PDF_PARSE_FAILED, "unable to parse PDF structure") from exc

        encrypted = bool(reader.is_encrypted)
        page_count = len(reader.pages) if not encrypted else None
        has_text: Evidence = None
        has_images: Evidence = None
        if not encrypted and page_count:
            texts = []
            images: Evidence = False
            for page in reader.pages[: min(page_count, 5)]:
                texts.append(page.extract_text() or "")
                try:
                    images = bool(images) or bool(page.images)
                except Exception:
                    images = None
            has_text = any(t.strip() for t in texts) if all(isinstance(t, str) for t in texts) else None
            has_images = images

        has_bookmarks: Evidence = bool(reader.outline) if not encrypted else None
        has_forms: Evidence = None
        has_attachments: Evidence = None
        has_signatures: Evidence = None
        try:
            root = reader.trailer["/Root"]
            acro = root.get("/AcroForm")
            if acro:
                has_forms = True
                has_signatures = None
        except Exception:
            pass

        return DocumentProfile(
            fingerprint=request.fingerprint,
            pdf_version=reader.pdf_header,
            page_count=page_count,
            encrypted=encrypted,
            password_required=encrypted,
            has_text=has_text,
            has_images=has_images,
            has_forms=has_forms,
            has_signatures=has_signatures,
            has_bookmarks=has_bookmarks,
            has_attachments=has_attachments,
            probe_engine=self.engine_id,
            probe_engine_version=self.engine_version,
        )

    @staticmethod
    def _open(path: str) -> pypdf.PdfReader:
        try:
            reader = pypdf.PdfReader(path, strict=False)
        except pypdf.errors.PdfReadError as exc:
            raise ToolError(ErrorCode.PDF_PARSE_FAILED, "unable to parse PDF structure") from exc
        if reader.is_encrypted:
            raise ToolError(
                ErrorCode.PDF_ENCRYPTED_PASSWORD_REQUIRED,
                "encrypted PDF requires an authorized password reference",
            )
        return reader

    @staticmethod
    def _add_pages(writer: pypdf.PdfWriter, reader: pypdf.PdfReader, pages: list[int]) -> None:
        for page_no in pages:
            writer.add_page(reader.pages[page_no - 1])

    @staticmethod
    def _copy_metadata(writer: pypdf.PdfWriter, reader: pypdf.PdfReader) -> None:
        if reader.metadata:
            writer.add_metadata(
                {str(k): str(v) for k, v in reader.metadata.items() if v is not None}
            )

    @staticmethod
    def _write_staged(writer: pypdf.PdfWriter, staging: Path, filename: str) -> dict[str, Any]:
        out_path = staging / filename
        with open(out_path, "wb") as f:
            writer.write(f)
        return {
            "staged_path": str(out_path),
            "filename": filename,
            "expected_pages": len(writer.pages),
        }

    def execute(self, plan: ExecutionPlan, context: TaskContext) -> Mapping[str, Any]:
        args = plan.normalized_arguments
        staging = Path(plan.staging_workspace)
        staging.mkdir(parents=True, exist_ok=True)
        op = plan.operation

        if op == "inspect":
            reader = self._open(args["source"]["path"])
            context.report_progress("inspect", 1, 1)
            meta = reader.metadata or {}
            return {
                "pdf_version": reader.pdf_header,
                "page_count": len(reader.pages),
                "metadata": {str(k): str(v) for k, v in meta.items() if v is not None},
                "page_sizes_pt": [
                    {"width": float(p.mediabox.width), "height": float(p.mediabox.height)}
                    for p in reader.pages
                ],
                "encrypted": bool(reader.is_encrypted),
                "bookmark_count": len(reader.outline),
            }

        if op == "split_pages":
            reader = self._open(args["source"]["path"])
            ranges: list[dict[str, int]] = args["ranges_parsed"]
            outputs: list[dict[str, Any]] = []
            for idx, r in enumerate(ranges, start=1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                writer = pypdf.PdfWriter()
                self._add_pages(writer, reader, list(range(r["start"], r["end"] + 1)))
                filename = args["name_template"].format(
                    stem=Path(args["source"]["path"]).stem,
                    index=idx,
                    start=r["start"],
                    end=r["end"],
                )
                outputs.append(self._write_staged(writer, staging, filename))
                context.report_progress("split_pages", idx, len(ranges))
            return {"staged_outputs": outputs}

        if op == "select_pages":
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, args["pages"])
            self._copy_metadata(writer, reader)
            filename = args.get("filename") or f"{Path(args['source']['path']).stem}_selected.pdf"
            context.report_progress("select_pages", len(args["pages"]), len(args["pages"]))
            return {"staged_outputs": [self._write_staged(writer, staging, filename)]}

        if op == "merge_documents":
            writer = pypdf.PdfWriter()
            inputs: list[dict[str, Any]] = args["inputs_parsed"]
            for idx, item in enumerate(inputs, start=1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                reader = self._open(item["path"])
                pages: list[int] | None = item.get("pages")
                # append() imports outlines and AcroForm where pypdf supports them
                zero_based = [p - 1 for p in pages] if pages is not None else None
                writer.append(reader, pages=zero_based, import_outline=args.get("import_outline", True))
                if idx == 1:
                    self._copy_metadata(writer, reader)
                context.report_progress("merge_documents", idx, len(inputs))
            filename = args.get("filename") or "merged.pdf"
            return {"staged_outputs": [self._write_staged(writer, staging, filename)]}

        if op == "rotate_pages":
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, len(reader.pages) + 1)))
            self._copy_metadata(writer, reader)
            angle: int = args["angle"]
            selected = set(args["pages"])
            for idx, page in enumerate(writer.pages, start=1):
                if idx in selected:
                    page.rotate(angle)
            filename = args.get("filename") or f"{Path(args['source']['path']).stem}_rotated.pdf"
            context.report_progress("rotate_pages", len(args["pages"]), len(args["pages"]))
            return {"staged_outputs": [self._write_staged(writer, staging, filename)]}

        if op == "extract_text":
            reader = self._open(args["source"]["path"])
            if args.get("reading_order") == "layout":
                pages_text = [p.extract_text(extraction_mode="layout") or "" for p in reader.pages]
            else:
                pages_text = [p.extract_text() or "" for p in reader.pages]
            sep = "\n\n" if args.get("join_with") == "blank_line" else "\f"
            content = sep.join(pages_text)
            filename = args.get("filename") or f"{Path(args['source']['path']).stem}.txt"
            out_path = staging / filename
            out_path.write_text(content, encoding="utf-8")
            context.report_progress("extract_text", len(pages_text), len(pages_text))
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "page_count": len(pages_text),
                "text_length": len(content),
            }

        if op == "compress_lossless":
            source = args["source"]["path"]
            reader = self._open(source)
            filename = args.get("filename") or f"{Path(source).stem}_optimized.pdf"
            staged = _optimize_lossless(reader, staging, filename)
            context.report_progress("compress_lossless", 1, 1)
            return {
                "staged_outputs": [staged],
                "input_bytes": Path(source).stat().st_size,
                "output_bytes": Path(staged["staged_path"]).stat().st_size,
            }

        if op == "validate_structure":
            source = args["source"]["path"]
            issues: list[str] = []
            strict_ok = True
            tail = Path(source).read_bytes()[-2048:].decode("latin-1")
            checks = {"strict_parse": False, "xref_present": "startxref" in tail, "trailer_has_root": False, "page_tree_walkable": False}
            pdf_version = None
            page_count = None
            try:
                reader = pypdf.PdfReader(source, strict=True)
                checks["strict_parse"] = True
                pdf_version = reader.pdf_header
                checks["trailer_has_root"] = "/Root" in str(reader.trailer)
                page_count = len(reader.pages)
                for page in reader.pages:
                    _ = page.mediabox
                checks["page_tree_walkable"] = True
            except Exception as exc:
                issues.append(f"strict_parse_failed: {type(exc).__name__}: {exc}")
            context.report_progress("validate_structure", 1, 1)
            return {
                "valid": all(checks.values()) and not issues,
                "pdf_version": pdf_version,
                "page_count": page_count,
                "checks": checks,
                "issues": issues,
            }

        if op == "encrypt":
            from pypdf.constants import UserAccessPermissions

            source = args["source"]["path"]
            reader = self._open(source)
            writer = pypdf.PdfWriter(clone_from=reader)
            flag = UserAccessPermissions(0)
            for name in args["permissions"]:
                flag |= getattr(UserAccessPermissions, PERMISSION_MAP[name])
            writer.encrypt(
                user_password=args["user_password"],
                owner_password=args.get("owner_password") or args["user_password"],
                algorithm="AES-256",
                permissions_flag=flag,
            )
            filename = args.get("filename") or f"{Path(source).stem}_encrypted.pdf"
            staged = self._write_staged(writer, staging, filename)
            context.report_progress("encrypt", 1, 1)
            return {
                "staged_outputs": [staged],
                "algorithm": "AES-256",
                "permissions": list(args["permissions"]),
            }

        if op == "decrypt":
            source = args["source"]["path"]
            reader = pypdf.PdfReader(source, strict=False)
            if not reader.is_encrypted:
                raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "input PDF is not encrypted")
            result = reader.decrypt(args["password"])
            if not result:
                raise ToolError(
                    ErrorCode.PDF_ENCRYPTED_PASSWORD_REQUIRED,
                    "incorrect password or unsupported encryption",
                )
            writer = pypdf.PdfWriter(clone_from=reader)
            filename = args.get("filename") or f"{Path(source).stem}_decrypted.pdf"
            staged = self._write_staged(writer, staging, filename)
            context.report_progress("decrypt", 1, 1)
            return {"staged_outputs": [staged], "decrypted": True}

        if op in ("fill_form", "flatten_form"):
            from pypdf.generic import ArrayObject, NameObject

            source = args["source"]["path"]
            reader = self._open(source)
            fields = reader.get_fields() or {}
            writer = pypdf.PdfWriter(clone_from=reader)

            if op == "fill_form":
                values: dict[str, str] = args["values"]
                unknown = [k for k in values if k not in fields]
                if unknown:
                    raise ToolError(
                        ErrorCode.PDF_UNSUPPORTED_FEATURE,
                        f"unknown form fields: {', '.join(unknown)}",
                    )
            else:
                values = {
                    name: str(obj["/V"])
                    for name, obj in fields.items()
                    if obj.get("/V") is not None
                }

            def local_values(page) -> dict[str, str]:
                annots = page.get("/Annots") or []
                found = {}
                for ref in annots:
                    obj = ref.get_object()
                    if obj.get("/Subtype") == "/Widget":
                        name = str(obj.get("/T", ""))
                        if name in values:
                            found[name] = values[name]
                return found

            flattened = op == "flatten_form"
            for page in writer.pages:
                lv = local_values(page)
                if lv:
                    writer.update_page_form_field_values(
                        page, lv, auto_regenerate=True, flatten=flattened
                    )
                if flattened:
                    annots = page.get("/Annots")
                    if annots:
                        kept = ArrayObject()
                        for ref in annots:
                            if ref.get_object().get("/Subtype") != "/Widget":
                                kept.append(ref)
                        if kept:
                            page[NameObject("/Annots")] = kept
                        elif NameObject("/Annots") in page:
                            del page[NameObject("/Annots")]
            if flattened and NameObject("/AcroForm") in writer._root_object:
                del writer._root_object[NameObject("/AcroForm")]

            filename = args.get("filename") or (
                f"{Path(source).stem}_flattened.pdf" if flattened else f"{Path(source).stem}_filled.pdf"
            )
            staged = self._write_staged(writer, staging, filename)
            context.report_progress(op, 1, 1)
            return {
                "staged_outputs": [staged],
                "form_field_count": len(fields),
                "updated_fields": list(values.keys()) if not flattened else [],
                "flattened": flattened,
            }

        if op == "reorder_pages":
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, args["pages"])
            self._copy_metadata(writer, reader)
            staged = self._write_staged(writer, staging, args["filename"])
            context.report_progress("reorder_pages", len(args["pages"]), len(args["pages"]))
            return {"staged_outputs": [staged], "order": list(args["pages"])}

        if op == "crop_pages":
            from pypdf.generic import RectangleObject

            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, len(reader.pages) + 1)))
            self._copy_metadata(writer, reader)
            selected = set(args["pages"])
            top = mm_to_pt(args["margin_top_mm"])
            bottom = mm_to_pt(args["margin_bottom_mm"])
            left = mm_to_pt(args["margin_left_mm"])
            right = mm_to_pt(args["margin_right_mm"])
            cropped: list[int] = []
            for idx, page in enumerate(writer.pages, start=1):
                if idx not in selected:
                    continue
                mb = page.mediabox
                x0 = float(mb.left) + left
                x1 = float(mb.right) - right
                y0 = float(mb.bottom) + bottom
                y1 = float(mb.top) - top
                if x1 - x0 <= 1.0 or y1 - y0 <= 1.0:
                    raise ToolError(ErrorCode.INVALID_PARAMS, f"crop margins exceed page {idx} size")
                page.cropbox = RectangleObject([x0, y0, x1, y1])
                cropped.append(idx)
            staged = self._write_staged(writer, staging, args["filename"])
            context.report_progress("crop_pages", len(cropped), len(cropped))
            return {"staged_outputs": [staged], "cropped_pages": cropped}

        if op == "resize_pages":
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            target_w = float(args["target_width_pt"])
            target_h = float(args["target_height_pt"])
            selected = set(args["pages"])
            total = len(reader.pages)
            for idx, src in enumerate(reader.pages, start=1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                if idx in selected:
                    blank = writer.add_blank_page(width=target_w, height=target_h)
                    blank.merge_transformed_page(
                        src, _fit_transform(src, target_w, target_h, args["fit"]), over=True
                    )
                else:
                    writer.add_page(src)
                context.report_progress("resize_pages", idx, total)
            self._copy_metadata(writer, reader)
            staged = self._write_staged(writer, staging, args["filename"])
            return {"staged_outputs": [staged], "resized_pages": len(selected)}

        if op == "nup":
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._copy_metadata(writer, reader)
            sheet_w = float(args["sheet_width_pt"])
            sheet_h = float(args["sheet_height_pt"])
            cols, rows = int(args["cols"]), int(args["rows"])
            margin, gap = float(args["margin_pt"]), float(args["gap_pt"])
            cell_w = (sheet_w - 2 * margin - (cols - 1) * gap) / cols
            cell_h = (sheet_h - 2 * margin - (rows - 1) * gap) / rows
            pages = list(args["pages"])
            per_sheet = int(args["pages_per_sheet"])
            total_sheets = (len(pages) + per_sheet - 1) // per_sheet
            sheets = 0
            for start in range(0, len(pages), per_sheet):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                chunk = pages[start : start + per_sheet]
                sheet = writer.add_blank_page(width=sheet_w, height=sheet_h)
                for pos, page_no in enumerate(chunk):
                    col = pos % cols
                    row = pos // cols
                    x = margin + col * (cell_w + gap)
                    y = sheet_h - margin - (row + 1) * cell_h - row * gap
                    src = reader.pages[page_no - 1]
                    sheet.merge_transformed_page(
                        src, _fit_transform(src, cell_w, cell_h, "contain", x, y), over=True
                    )
                sheets += 1
                context.report_progress("nup", sheets, total_sheets)
            staged = self._write_staged(writer, staging, args["filename"])
            return {"staged_outputs": [staged], "sheets": sheets, "pages_placed": len(pages)}

        if op == "split_fixed":
            reader = self._open(args["source"]["path"])
            stem = Path(args["source"]["path"]).stem
            chunks = args["chunks"]
            outputs: list[dict[str, Any]] = []
            for i, chunk in enumerate(chunks, start=1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                writer = pypdf.PdfWriter()
                self._add_pages(writer, reader, list(range(chunk["start"], chunk["end"] + 1)))
                self._copy_metadata(writer, reader)
                filename = args["name_template"].format(
                    stem=stem, index=chunk["index"], start=chunk["start"], end=chunk["end"]
                )
                outputs.append(self._write_staged(writer, staging, filename))
                context.report_progress("split_fixed", i, len(chunks))
            return {"staged_outputs": outputs, "part_count": len(outputs)}

        if op == "split_odd_even":
            reader = self._open(args["source"]["path"])
            stem = Path(args["source"]["path"]).stem
            outputs: list[dict[str, Any]] = []
            for kind, pages in (("odd", args["odd_pages"]), ("even", args["even_pages"])):
                if not pages:
                    continue
                writer = pypdf.PdfWriter()
                self._add_pages(writer, reader, list(pages))
                self._copy_metadata(writer, reader)
                filename = args["name_template"].format(stem=stem, kind=kind)
                outputs.append(self._write_staged(writer, staging, filename))
            context.report_progress("split_odd_even", 1, 1)
            return {
                "staged_outputs": outputs,
                "odd_pages": len(args["odd_pages"]),
                "even_pages": len(args["even_pages"]),
            }

        if op == "split_bookmarks":
            reader = self._open(args["source"]["path"])
            total = len(reader.pages)
            level = int(args["level"])

            def walk(items, depth: int) -> list[tuple[int, str, int]]:
                collected: list[tuple[int, str, int]] = []
                for item in items:
                    if isinstance(item, list):
                        collected.extend(walk(item, depth + 1))
                    else:
                        try:
                            page_index = reader.get_destination_page_number(item)
                        except Exception:
                            page_index = -1
                        collected.append((depth, str(getattr(item, "title", "") or ""), page_index))
                return collected

            entries = walk(reader.outline, 1) if reader.outline else []
            targets = [
                (title, page_index + 1)
                for depth, title, page_index in entries
                if depth == level and page_index >= 0
            ]
            if not targets:
                raise ToolError(ErrorCode.INVALID_PARAMS, f"no bookmarks found at level {level}")
            targets.sort(key=lambda item: item[1])
            unique: list[tuple[str, int]] = []
            for title, start in targets:
                if unique and start <= unique[-1][1]:
                    continue
                unique.append((title, start))
            stem = Path(args["source"]["path"]).stem
            outputs = []
            for i, (title, start) in enumerate(unique):
                end = unique[i + 1][1] - 1 if i + 1 < len(unique) else total
                if start > total or end < start:
                    continue
                writer = pypdf.PdfWriter()
                self._add_pages(writer, reader, list(range(start, end + 1)))
                self._copy_metadata(writer, reader)
                filename = args["name_template"].format(
                    stem=stem, index=i + 1, title=_safe_filename_part(title), start=start, end=end
                )
                outputs.append(self._write_staged(writer, staging, filename))
                context.report_progress("split_bookmarks", len(outputs), len(unique))
            if not outputs:
                raise ToolError(ErrorCode.INVALID_PARAMS, "bookmarks do not point to valid pages")
            return {"staged_outputs": outputs, "chapter_count": len(outputs)}

        if op == "split_size":
            reader = self._open(args["source"]["path"])
            total = len(reader.pages)
            max_bytes = int(args["max_bytes"])

            def measure(pages: list[int]) -> int:
                writer = pypdf.PdfWriter()
                self._add_pages(writer, reader, pages)
                self._copy_metadata(writer, reader)
                buf = io.BytesIO()
                writer.write(buf)
                return len(buf.getvalue())

            chunks: list[list[int]] = []
            current: list[int] = []
            for page_no in range(1, total + 1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                trial = current + [page_no]
                if current and measure(trial) > max_bytes:
                    chunks.append(current)
                    current = [page_no]
                else:
                    current = trial
            if current:
                chunks.append(current)
            stem = Path(args["source"]["path"]).stem
            outputs = []
            oversize: list[str] = []
            for i, chunk in enumerate(chunks, start=1):
                writer = pypdf.PdfWriter()
                self._add_pages(writer, reader, chunk)
                self._copy_metadata(writer, reader)
                filename = args["name_template"].format(
                    stem=stem, index=i, start=chunk[0], end=chunk[-1]
                )
                staged = self._write_staged(writer, staging, filename)
                if Path(staged["staged_path"]).stat().st_size > max_bytes:
                    oversize.append(filename)
                outputs.append(staged)
                context.report_progress("split_size", i, len(chunks))
            return {"staged_outputs": outputs, "part_count": len(outputs), "oversize_parts": oversize}

        if op == "interleave":
            reader_a = self._open(args["first"]["path"])
            reader_b = self._open(args["second"]["path"])
            pages_a, pages_b = list(args["pages_first"]), list(args["pages_second"])
            if args["start_with"] == "second":
                first_reader, first_pages, second_reader, second_pages = reader_b, pages_b, reader_a, pages_a
            else:
                first_reader, first_pages, second_reader, second_pages = reader_a, pages_a, reader_b, pages_b
            writer = pypdf.PdfWriter()
            total = max(len(first_pages), len(second_pages))
            for i in range(total):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                if i < len(first_pages):
                    writer.add_page(first_reader.pages[first_pages[i] - 1])
                if i < len(second_pages):
                    writer.add_page(second_reader.pages[second_pages[i] - 1])
                context.report_progress("interleave", i + 1, total)
            self._copy_metadata(writer, reader_a)
            staged = self._write_staged(writer, staging, args["filename"])
            return {
                "staged_outputs": [staged],
                "pages_from_first": len(pages_a),
                "pages_from_second": len(pages_b),
            }

        if op == "set_metadata":
            source = args["source"]["path"]
            reader = self._open(source)
            writer = pypdf.PdfWriter(clone_from=reader)
            if args.get("clear_existing"):
                writer._info = None
                if "/Metadata" in writer._root_object:
                    del writer._root_object["/Metadata"]
            updates: dict[str, str] = {}
            for key, field in (
                ("/Title", "title"),
                ("/Author", "author"),
                ("/Subject", "subject"),
                ("/Keywords", "keywords"),
                ("/Creator", "creator"),
                ("/Producer", "producer"),
            ):
                value = args.get(field)
                if value is not None:
                    updates[key] = str(value)
            if updates:
                writer.add_metadata(updates)
            staged = self._write_staged(writer, staging, args["filename"])
            context.report_progress("set_metadata", 1, 1)
            meta = writer.metadata or {}
            return {
                "staged_outputs": [staged],
                "metadata": {str(k): str(v) for k, v in meta.items()},
            }

        if op == "to_images":
            from PySide6.QtGui import QImage

            source = args["source"]["path"]
            ext = args["format"]
            fmt = "JPEG" if ext == "jpg" else ext.upper()
            prefix = args["filename_prefix"]
            doc = pdfium.PdfDocument(source)
            outputs = []
            try:
                for idx, page_no in enumerate(args["pages"], start=1):
                    if context.is_cancelled():
                        raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                    page = doc[page_no - 1]
                    try:
                        bitmap = page.render(scale=args["dpi"] / 72.0)
                        data = bytes(bitmap.buffer)
                        image = QImage(
                            data, bitmap.width, bitmap.height, bitmap.stride, QImage.Format.Format_BGR888
                        )
                        filename = f"{prefix}_p{page_no:03d}.{ext}"
                        out_path = staging / filename
                        ok = image.save(str(out_path), fmt, int(args["quality"]))
                    finally:
                        page.close()
                    if not ok:
                        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, f"image encoder unavailable: {ext}")
                    outputs.append({"staged_path": str(out_path), "filename": filename, "expected_pages": None})
                    context.report_progress("to_images", idx, len(args["pages"]))
            finally:
                doc.close()
            return {
                "staged_outputs": outputs,
                "image_count": len(outputs),
                "dpi": args["dpi"],
                "format": ext,
            }

        if op == "from_images":
            from PySide6.QtCore import QMarginsF, QRectF, QSizeF, Qt
            from PySide6.QtGui import (
                QColor,
                QImageReader,
                QPageLayout,
                QPageSize,
                QPainter,
                QPdfWriter,
            )

            _ensure_qt_app()
            image_paths = [str(p) for p in args["images"]]
            probe_reader = QImageReader(image_paths[0])
            probe_reader.setAutoTransform(True)
            first_size = probe_reader.size()
            if not first_size.isValid():
                raise ToolError(
                    ErrorCode.PDF_UNSUPPORTED_FEATURE,
                    f"unable to read image: {Path(image_paths[0]).name}",
                )
            out_path = staging / args["filename"]
            writer = QPdfWriter(str(out_path))
            writer.setResolution(96)
            page_size = args["page_size"]
            orientation = args["orientation"]
            if page_size == "auto":
                width_mm = first_size.width() / 96.0 * 25.4
                height_mm = first_size.height() / 96.0 * 25.4
                if orientation == "auto":
                    orientation = "landscape" if width_mm > height_mm else "portrait"
                if (orientation == "landscape") != (width_mm > height_mm):
                    width_mm, height_mm = height_mm, width_mm
                writer.setPageSize(
                    QPageSize(QSizeF(width_mm, height_mm), QPageSize.Unit.Millimeter, "Custom")
                )
            else:
                page_ids = {
                    "a4": QPageSize.PageSizeId.A4,
                    "a3": QPageSize.PageSizeId.A3,
                    "a5": QPageSize.PageSizeId.A5,
                    "letter": QPageSize.PageSizeId.Letter,
                }
                writer.setPageSize(QPageSize(page_ids[page_size]))
                if orientation == "auto":
                    orientation = "portrait"
                writer.setPageOrientation(
                    QPageLayout.Orientation.Landscape
                    if orientation == "landscape"
                    else QPageLayout.Orientation.Portrait
                )
            writer.setPageMargins(
                QMarginsF(
                    args["margin_mm"], args["margin_mm"], args["margin_mm"], args["margin_mm"]
                ),
                QPageLayout.Unit.Millimeter,
            )
            painter = QPainter(writer)
            if not painter.isActive():
                raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unable to start PDF painter")
            background = QColor("black") if args["background"] == "black" else QColor("white")
            rect = QRectF(0, 0, writer.width(), writer.height())
            target_w, target_h = int(rect.width()), int(rect.height())
            fit = args["fit"]
            page_total = 0
            try:
                for path in image_paths:
                    if context.is_cancelled():
                        raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                    reader = QImageReader(path)
                    reader.setAutoTransform(True)
                    frame_count = max(1, reader.imageCount())
                    for frame in range(frame_count):
                        if context.is_cancelled():
                            raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                        if frame > 0 and not reader.jumpToImage(frame):
                            break
                        image = reader.read()
                        if image.isNull():
                            if frame == 0:
                                raise ToolError(
                                    ErrorCode.PDF_UNSUPPORTED_FEATURE,
                                    f"unable to read image: {Path(path).name}",
                                )
                            break
                        if page_total > 0 and not writer.newPage():
                            raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "unable to add PDF page")
                        painter.fillRect(rect, background)
                        if fit == "stretch":
                            scaled = image.scaled(
                                target_w,
                                target_h,
                                Qt.AspectRatioMode.IgnoreAspectRatio,
                                Qt.TransformationMode.SmoothTransformation,
                            )
                            painter.drawImage(int(rect.left()), int(rect.top()), scaled)
                        elif fit == "cover":
                            scaled = image.scaled(
                                target_w,
                                target_h,
                                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                Qt.TransformationMode.SmoothTransformation,
                            )
                            painter.setClipRect(rect)
                            painter.drawImage(
                                int(rect.left() + (target_w - scaled.width()) / 2),
                                int(rect.top() + (target_h - scaled.height()) / 2),
                                scaled,
                            )
                            painter.setClipping(False)
                        else:
                            scaled = image.scaled(
                                target_w,
                                target_h,
                                Qt.AspectRatioMode.KeepAspectRatio,
                                Qt.TransformationMode.SmoothTransformation,
                            )
                            painter.drawImage(
                                int(rect.left() + (target_w - scaled.width()) / 2),
                                int(rect.top() + (target_h - scaled.height()) / 2),
                                scaled,
                            )
                        page_total += 1
                        context.report_progress("from_images", page_total, max(len(image_paths), page_total))
            finally:
                painter.end()
            expected = page_total
            return {
                "staged_outputs": [
                    {
                        "staged_path": str(out_path),
                        "filename": args["filename"],
                        "expected_pages": expected,
                    }
                ],
                "image_count": expected,
            }

        if op == "watermark":
            from PySide6.QtCore import Qt
            from PySide6.QtGui import QColor, QFontMetricsF, QImageReader, QPainter

            _ensure_qt_app()
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, len(reader.pages) + 1)))
            self._copy_metadata(writer, reader)
            selected = set(args["pages"])
            kind = args["kind"]
            text = args.get("text") or ""
            image = None
            if kind == "image":
                image_reader = QImageReader(str(args["image_path"]))
                image_reader.setAutoTransform(True)
                image = image_reader.read()
                if image.isNull():
                    raise ToolError(
                        ErrorCode.PDF_UNSUPPORTED_FEATURE,
                        f"unable to read watermark image: {Path(args['image_path']).name}",
                    )
            color = QColor(args["color"])
            if not color.isValid():
                raise ToolError(ErrorCode.INVALID_PARAMS, f"invalid watermark color: {args['color']}")
            opacity = float(args["opacity"])
            angle = float(args["rotation"])
            tile = bool(args["tile"])
            pages_done: list[int] = []
            for idx, page in enumerate(writer.pages, start=1):
                if idx not in selected:
                    continue
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                mb = page.mediabox
                width_pt, height_pt = float(mb.width), float(mb.height)
                rotation = int(page.get("/Rotate", 0)) % 360
                disp_w, disp_h = (height_pt, width_pt) if rotation in (90, 270) else (width_pt, height_pt)

                def draw(painter, width, height, disp_w=disp_w, disp_h=disp_h, rotation=rotation):
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                    painter.translate(width / 2.0, height / 2.0)
                    if rotation:
                        painter.rotate(-rotation)
                    painter.setOpacity(opacity)
                    if kind == "text":
                        font = _content_font(int(args["font_size"]))
                        painter.setFont(font)
                        painter.setPen(color)
                        metrics = QFontMetricsF(font)
                        rect = metrics.boundingRect(text)
                        painter.rotate(angle)
                        if tile:
                            step_x = max(rect.width() + 60.0, disp_w * 0.35)
                            step_y = max(rect.height() * 3.0, disp_h * 0.18)
                            cols = int(disp_w / step_x) + 3
                            rows = int(disp_h / step_y) + 3
                            for iy in range(-rows, rows + 1):
                                for ix in range(-cols, cols + 1):
                                    painter.drawText(
                                        int(ix * step_x - rect.width() / 2.0), int(iy * step_y), text
                                    )
                        else:
                            painter.drawText(
                                int(-rect.width() / 2.0), int(rect.height() / 2.0), text
                            )
                    else:
                        target_w = max(1.0, disp_w * float(args["image_scale"]))
                        target_h = max(1.0, target_w * image.height() / max(1, image.width()))
                        scaled = image.scaled(
                            int(target_w),
                            int(target_h),
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                        painter.rotate(angle)
                        if tile:
                            step_x = scaled.width() + 48.0
                            step_y = scaled.height() + 48.0
                            cols = int(disp_w / step_x) + 3
                            rows = int(disp_h / step_y) + 3
                            for iy in range(-rows, rows + 1):
                                for ix in range(-cols, cols + 1):
                                    painter.drawImage(
                                        int(ix * step_x - scaled.width() / 2.0),
                                        int(iy * step_y - scaled.height() / 2.0),
                                        scaled,
                                    )
                        else:
                            painter.drawImage(
                                int(-scaled.width() / 2.0), int(-scaled.height() / 2.0), scaled
                            )

                overlay_path = staging / f".overlay-{idx}.pdf"
                _make_overlay(overlay_path, width_pt, height_pt, draw)
                overlay_page = pypdf.PdfReader(str(overlay_path)).pages[0]
                page.merge_page(overlay_page, over=not args["behind"])
                pages_done.append(idx)
                context.report_progress("watermark", len(pages_done), len(selected))
            staged = self._write_staged(writer, staging, args["filename"])
            return {"staged_outputs": [staged], "watermarked_pages": pages_done, "kind": kind}

        if op == "add_page_numbers":
            from PySide6.QtCore import QRectF, Qt
            from PySide6.QtGui import QColor, QFontMetricsF, QPainter

            _ensure_qt_app()
            reader = self._open(args["source"]["path"])
            total_pages = len(reader.pages)
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, total_pages + 1)))
            self._copy_metadata(writer, reader)
            selected = list(args["pages"])
            margin = mm_to_pt(args["margin_mm"])
            color = QColor(args["color"])
            position = args["position"]
            numbered: list[int] = []
            for order, page_no in enumerate(selected):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                label = args["format"].format(page=args["start_at"] + order, total=total_pages)
                page = writer.pages[page_no - 1]
                mb = page.mediabox
                width_pt, height_pt = float(mb.width), float(mb.height)
                rotation = int(page.get("/Rotate", 0)) % 360
                disp_w, disp_h = (height_pt, width_pt) if rotation in (90, 270) else (width_pt, height_pt)

                def draw(
                    painter,
                    width,
                    height,
                    disp_w=disp_w,
                    disp_h=disp_h,
                    rotation=rotation,
                    label=label,
                ):
                    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                    painter.translate(width / 2.0, height / 2.0)
                    if rotation:
                        painter.rotate(-rotation)
                    font = _content_font(int(args["font_size"]))
                    painter.setFont(font)
                    painter.setPen(color)
                    metrics = QFontMetricsF(font)
                    line_h = metrics.height()
                    box_w = disp_w - 2 * margin
                    top = position.startswith("top")
                    y0 = -disp_h / 2.0 + margin if top else disp_h / 2.0 - margin - line_h
                    flags = Qt.AlignmentFlag.AlignVCenter
                    if position.endswith("left"):
                        flags |= Qt.AlignmentFlag.AlignLeft
                    elif position.endswith("right"):
                        flags |= Qt.AlignmentFlag.AlignRight
                    else:
                        flags |= Qt.AlignmentFlag.AlignHCenter
                    painter.drawText(QRectF(-disp_w / 2.0 + margin, y0, box_w, line_h), int(flags), label)

                overlay_path = staging / f".overlay-{page_no}.pdf"
                _make_overlay(overlay_path, width_pt, height_pt, draw)
                overlay_page = pypdf.PdfReader(str(overlay_path)).pages[0]
                page.merge_page(overlay_page, over=True)
                numbered.append(page_no)
                context.report_progress("add_page_numbers", len(numbered), len(selected))
            staged = self._write_staged(writer, staging, args["filename"])
            return {"staged_outputs": [staged], "numbered_pages": numbered}

        if op == "add_text":
            from PySide6.QtCore import QRectF, Qt
            from PySide6.QtGui import QColor, QPainter

            _ensure_qt_app()
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, len(reader.pages) + 1)))
            self._copy_metadata(writer, reader)
            selected = list(args["pages"])
            color = QColor(args["color"])
            if not color.isValid():
                raise ToolError(ErrorCode.INVALID_PARAMS, f"invalid text color: {args['color']}")
            horizontal = {
                "left": Qt.AlignmentFlag.AlignLeft,
                "center": Qt.AlignmentFlag.AlignHCenter,
                "right": Qt.AlignmentFlag.AlignRight,
            }[args["align"]]
            wrap = args.get("box_width_mm") is not None
            flags = horizontal | Qt.AlignmentFlag.AlignTop
            if wrap:
                flags |= Qt.TextFlag.TextWordWrap
            text = args["text"]
            angle = float(args["rotation"])
            opacity = float(args["opacity"])
            placed: list[int] = []
            for page_no in selected:
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                page = writer.pages[page_no - 1]
                mb = page.mediabox
                width_pt, height_pt = float(mb.width), float(mb.height)
                rotation = int(page.get("/Rotate", 0)) % 360
                disp_w, disp_h = (height_pt, width_pt) if rotation in (90, 270) else (width_pt, height_pt)
                x_pt = mm_to_pt(args["x_mm"])
                y_pt = mm_to_pt(args["y_mm"])
                if x_pt >= disp_w - 2.0 or y_pt >= disp_h - 2.0:
                    raise ToolError(ErrorCode.INVALID_PARAMS, f"text position outside page {page_no}")
                if wrap:
                    box_w = mm_to_pt(args["box_width_mm"])
                    if x_pt + box_w > disp_w + 0.5:
                        raise ToolError(ErrorCode.INVALID_PARAMS, f"text box exceeds page width on page {page_no}")
                else:
                    box_w = disp_w - x_pt - 4.0
                box_h = disp_h - y_pt - 2.0

                def draw(
                    painter,
                    width,
                    height,
                    disp_w=disp_w,
                    disp_h=disp_h,
                    rotation=rotation,
                    x_pt=x_pt,
                    y_pt=y_pt,
                    box_w=box_w,
                    box_h=box_h,
                ):
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                    painter.translate(width / 2.0, height / 2.0)
                    if rotation:
                        painter.rotate(-rotation)
                    painter.setOpacity(opacity)
                    font = _content_font(int(args["font_size"]), bool(args["bold"]))
                    painter.setFont(font)
                    painter.setPen(color)
                    painter.translate(-disp_w / 2.0 + x_pt, -disp_h / 2.0 + y_pt)
                    if angle:
                        painter.rotate(angle)
                    painter.drawText(QRectF(0.0, 0.0, box_w, box_h), int(flags), text)

                overlay_path = staging / f".overlay-text-{page_no}.pdf"
                _make_overlay(overlay_path, width_pt, height_pt, draw)
                overlay_page = pypdf.PdfReader(str(overlay_path)).pages[0]
                page.merge_page(overlay_page, over=True)
                placed.append(page_no)
                context.report_progress("add_text", len(placed), len(selected))
            staged = self._write_staged(writer, staging, args["filename"])
            return {"staged_outputs": [staged], "text_pages": placed}

        if op == "add_image":
            from PySide6.QtCore import QRectF, Qt
            from PySide6.QtGui import QImageReader, QPainter

            _ensure_qt_app()
            image_reader = QImageReader(str(args["image_path"]))
            image_reader.setAutoTransform(True)
            image = image_reader.read()
            if image.isNull():
                raise ToolError(
                    ErrorCode.PDF_UNSUPPORTED_FEATURE,
                    f"unable to read image: {Path(args['image_path']).name}",
                )
            nat_w = image.width() / 96.0 * 72.0
            nat_h = image.height() / 96.0 * 72.0
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, len(reader.pages) + 1)))
            self._copy_metadata(writer, reader)
            selected = list(args["pages"])
            keep = bool(args["keep_aspect"])
            angle = float(args["rotation"])
            opacity = float(args["opacity"])
            placed = []
            for page_no in selected:
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                page = writer.pages[page_no - 1]
                mb = page.mediabox
                width_pt, height_pt = float(mb.width), float(mb.height)
                rotation = int(page.get("/Rotate", 0)) % 360
                disp_w, disp_h = (height_pt, width_pt) if rotation in (90, 270) else (width_pt, height_pt)
                x_pt = mm_to_pt(args["x_mm"])
                y_pt = mm_to_pt(args["y_mm"])
                if x_pt >= disp_w - 2.0 or y_pt >= disp_h - 2.0:
                    raise ToolError(ErrorCode.INVALID_PARAMS, f"image position outside page {page_no}")
                w_mm, h_mm = args.get("width_mm"), args.get("height_mm")
                if w_mm and h_mm:
                    box_w, box_h = mm_to_pt(w_mm), mm_to_pt(h_mm)
                elif w_mm:
                    box_w = mm_to_pt(w_mm)
                    box_h = box_w * nat_h / nat_w
                elif h_mm:
                    box_h = mm_to_pt(h_mm)
                    box_w = box_h * nat_w / nat_h
                else:
                    box_w, box_h = nat_w, nat_h
                    max_w, max_h = disp_w - x_pt - 2.0, disp_h - y_pt - 2.0
                    shrink = min(1.0, max_w / box_w, max_h / box_h)
                    box_w, box_h = box_w * shrink, box_h * shrink
                if x_pt + box_w > disp_w + 0.5 or y_pt + box_h > disp_h + 0.5:
                    raise ToolError(ErrorCode.INVALID_PARAMS, f"image box exceeds page {page_no}")

                def draw(
                    painter,
                    width,
                    height,
                    disp_w=disp_w,
                    disp_h=disp_h,
                    rotation=rotation,
                    x_pt=x_pt,
                    y_pt=y_pt,
                    box_w=box_w,
                    box_h=box_h,
                ):
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                    painter.translate(width / 2.0, height / 2.0)
                    if rotation:
                        painter.rotate(-rotation)
                    painter.setOpacity(opacity)
                    painter.translate(
                        -disp_w / 2.0 + x_pt + box_w / 2.0,
                        -disp_h / 2.0 + y_pt + box_h / 2.0,
                    )
                    if angle:
                        painter.rotate(angle)
                    target_w, target_h = box_w, box_h
                    if keep:
                        ratio = min(box_w / nat_w, box_h / nat_h)
                        target_w, target_h = nat_w * ratio, nat_h * ratio
                    painter.drawImage(
                        QRectF(-target_w / 2.0, -target_h / 2.0, target_w, target_h),
                        image,
                        QRectF(0.0, 0.0, float(image.width()), float(image.height())),
                    )

                overlay_path = staging / f".overlay-image-{page_no}.pdf"
                _make_overlay(overlay_path, width_pt, height_pt, draw)
                overlay_page = pypdf.PdfReader(str(overlay_path)).pages[0]
                page.merge_page(overlay_page, over=True)
                placed.append(page_no)
                context.report_progress("add_image", len(placed), len(selected))
            staged = self._write_staged(writer, staging, args["filename"])
            return {"staged_outputs": [staged], "image_pages": placed}

        if op == "compress_lossy":
            source = args["source"]["path"]
            dpi = int(args["dpi"])
            quality = int(args["quality"])
            grayscale = bool(args["grayscale"])
            staged, total = _rasterize_lossy(
                source, staging, args["filename"], dpi, quality, grayscale, context
            )
            return {
                "staged_outputs": [staged],
                "pages": total,
                "dpi": dpi,
                "quality": quality,
                "grayscale": grayscale,
                "output_bytes": Path(staged["staged_path"]).stat().st_size,
                "input_bytes": Path(source).stat().st_size,
            }

        if op == "compress_preset":
            source = args["source"]["path"]
            mode = args["mode"]
            if mode == "lossy":
                dpi, quality = int(args["dpi"]), int(args["quality"])
                staged, total = _rasterize_lossy(
                    source, staging, args["filename"], dpi, quality, bool(args["grayscale"]), context
                )
            else:
                reader = self._open(source)
                staged = _optimize_lossless(reader, staging, args["filename"])
                total = len(reader.pages)
                dpi, quality = None, None
                context.report_progress("compress_preset", total, total)
            input_bytes = Path(source).stat().st_size
            output_bytes = Path(staged["staged_path"]).stat().st_size
            return {
                "staged_outputs": [staged],
                "preset": args["preset"],
                "mode": mode,
                "pages": total,
                "dpi": dpi,
                "quality": quality,
                "grayscale": bool(args["grayscale"]) if mode == "lossy" else False,
                "input_bytes": input_bytes,
                "output_bytes": output_bytes,
                "ratio": round(output_bytes / input_bytes, 4) if input_bytes else None,
            }

        if op == "extract_images":
            import hashlib
            import zipfile

            _ensure_qt_app()
            source = args["source"]["path"]
            reader = self._open(source)
            filename = args.get("filename") or f"{Path(source).stem}_images.zip"
            out_path = staging / filename
            dedupe = bool(args.get("dedupe", True))
            min_pixels = int(args.get("min_pixels", 0))
            seen: set[str] = set()
            image_count = 0
            skipped = 0
            total = len(reader.pages)
            with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for page_no in range(1, total + 1):
                    if context.is_cancelled():
                        raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                    page = reader.pages[page_no - 1]
                    resources = page.get("/Resources")
                    xobjects = None
                    if resources is not None:
                        resources = resources.get_object() if hasattr(resources, "get_object") else resources
                        if isinstance(resources, dict):
                            xobjects = resources.get("/XObject")
                    if xobjects is not None:
                        xobjects = xobjects.get_object() if hasattr(xobjects, "get_object") else xobjects
                    if isinstance(xobjects, dict):
                        idx = 0
                        for _name, ref in xobjects.items():
                            obj = ref.get_object() if hasattr(ref, "get_object") else ref
                            if not isinstance(obj, dict) or str(obj.get("/Subtype")) != "/Image":
                                continue
                            try:
                                width = int(obj.get("/Width", 0))
                                height = int(obj.get("/Height", 0))
                            except (TypeError, ValueError):
                                continue
                            if width <= 0 or height <= 0 or width * height < min_pixels:
                                continue
                            idx += 1
                            export = _export_pdf_image(obj, width, height)
                            if export is None:
                                skipped += 1
                                continue
                            ext, data = export
                            digest = hashlib.sha256(data).hexdigest()
                            if dedupe and digest in seen:
                                continue
                            seen.add(digest)
                            entry_name = f"page{page_no:03d}_img{idx:02d}.{ext}"
                            zf.writestr(entry_name, data)
                            image_count += 1
                    context.report_progress("extract_images", page_no, total)
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "image_count": image_count,
                "pages": total,
                "skipped_images": skipped,
            }

        if op == "sanitize":
            from pypdf.generic import ArrayObject, NameObject

            source = args["source"]["path"]
            reader = self._open(source)
            writer = pypdf.PdfWriter(clone_from=reader)
            if args["remove_metadata"]:
                writer._info = None
            root = writer._root_object
            if args["remove_xmp"]:
                root.pop(NameObject("/Metadata"), None)
            if args["remove_scripts"]:
                root.pop(NameObject("/OpenAction"), None)
                root.pop(NameObject("/AA"), None)
                acro = root.get("/AcroForm")
                if acro is not None:
                    acro_obj = acro.get_object() if hasattr(acro, "get_object") else acro
                    if isinstance(acro_obj, dict):
                        acro_obj.pop(NameObject("/XFA"), None)
            names = root.get("/Names")
            if names is not None:
                names_obj = names.get_object() if hasattr(names, "get_object") else names
                if isinstance(names_obj, dict):
                    if args["remove_scripts"]:
                        names_obj.pop(NameObject("/JavaScript"), None)
                    if args["remove_attachments"]:
                        names_obj.pop(NameObject("/EmbeddedFiles"), None)
                    if not names_obj:
                        root.pop(NameObject("/Names"), None)
            if args["remove_attachments"]:
                root.pop(NameObject("/AF"), None)
            if args["remove_thumbnails"]:
                for page in writer.pages:
                    page.pop(NameObject("/Thumb"), None)
            if args["remove_scripts"]:
                for page in writer.pages:
                    page.pop(NameObject("/AA"), None)
            removed_links = 0
            if args["remove_links"]:
                for page in writer.pages:
                    annots = page.get("/Annots")
                    if annots is None:
                        continue
                    annots_obj = annots.get_object() if hasattr(annots, "get_object") else annots
                    if not isinstance(annots_obj, list):
                        continue
                    kept_annots = ArrayObject()
                    for ref in annots_obj:
                        annot = ref.get_object() if hasattr(ref, "get_object") else ref
                        if isinstance(annot, dict) and str(annot.get("/Subtype")) == "/Link":
                            removed_links += 1
                            continue
                        kept_annots.append(ref)
                    if len(kept_annots) == 0:
                        page.pop(NameObject("/Annots"), None)
                    else:
                        page[NameObject("/Annots")] = kept_annots
            staged = self._write_staged(writer, staging, args["filename"])
            return {
                "staged_outputs": [staged],
                "removed_links": removed_links,
                "remove_metadata": bool(args["remove_metadata"]),
                "remove_xmp": bool(args["remove_xmp"]),
                "remove_thumbnails": bool(args["remove_thumbnails"]),
                "remove_scripts": bool(args["remove_scripts"]),
                "remove_attachments": bool(args["remove_attachments"]),
                "remove_links": bool(args["remove_links"]),
            }

        if op == "booklet":
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._copy_metadata(writer, reader)
            total = int(args["padded_pages"])
            sheets = int(args["sheets"])
            page_count = int(args["page_count"])
            sheet_w = float(args["sheet_width_pt"])
            sheet_h = float(args["sheet_height_pt"])
            margin = float(args["margin_pt"])
            gap = float(args["gap_pt"])
            cell_w = (sheet_w - 2 * margin - gap) / 2.0
            cell_h = sheet_h - 2 * margin
            sides = sheets * 2
            done = 0
            for s in range(sheets):
                front = [total - 2 * s, 1 + 2 * s]
                back = [2 + 2 * s, total - 1 - 2 * s]
                for side in (front, back):
                    if context.is_cancelled():
                        raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                    sheet = writer.add_blank_page(width=sheet_w, height=sheet_h)
                    for col, page_no in enumerate(side):
                        if page_no < 1 or page_no > page_count:
                            continue
                        x = margin + col * (cell_w + gap)
                        src = reader.pages[page_no - 1]
                        sheet.merge_transformed_page(
                            src, _fit_transform(src, cell_w, cell_h, "contain", x, margin), over=True
                        )
                    done += 1
                    context.report_progress("booklet", done, sides)
            staged = self._write_staged(writer, staging, args["filename"])
            return {
                "staged_outputs": [staged],
                "sheets": sheets,
                "output_pages": sides,
                "padded_pages": total,
            }

        if op == "bates":
            from PySide6.QtGui import QColor, QPainter

            _ensure_qt_app()
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, len(reader.pages) + 1)))
            self._copy_metadata(writer, reader)
            selected = list(args["pages"])
            color = QColor(args["color"])
            if not color.isValid():
                raise ToolError(ErrorCode.INVALID_PARAMS, f"invalid bates color: {args['color']}")
            margin = mm_to_pt(args["margin_mm"])
            prefix, suffix = args["prefix"], args["suffix"]
            start, digits = int(args["start"]), int(args["digits"])
            position = args["position"]
            numbered: list[int] = []
            for order, page_no in enumerate(selected):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                label = f"{prefix}{start + order:0{digits}d}{suffix}"
                page = writer.pages[page_no - 1]
                mb = page.mediabox
                width_pt, height_pt = float(mb.width), float(mb.height)
                rotation = int(page.get("/Rotate", 0)) % 360
                disp_w, disp_h = (height_pt, width_pt) if rotation in (90, 270) else (width_pt, height_pt)

                def draw(painter, width, height, disp_w=disp_w, disp_h=disp_h, rotation=rotation, label=label):
                    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                    painter.translate(width / 2.0, height / 2.0)
                    if rotation:
                        painter.rotate(-rotation)
                    _draw_margin_text(
                        painter,
                        disp_w,
                        disp_h,
                        position,
                        margin,
                        label,
                        _content_font(int(args["font_size"])),
                        color,
                    )

                overlay_path = staging / f".overlay-bates-{page_no}.pdf"
                _make_overlay(overlay_path, width_pt, height_pt, draw)
                overlay_page = pypdf.PdfReader(str(overlay_path)).pages[0]
                page.merge_page(overlay_page, over=True)
                numbered.append(page_no)
                context.report_progress("bates", len(numbered), len(selected))
            staged = self._write_staged(writer, staging, args["filename"])
            return {
                "staged_outputs": [staged],
                "numbered_pages": numbered,
                "start": start,
                "digits": digits,
            }

        if op == "remove_blank_pages":
            from PySide6.QtGui import QImage

            _ensure_qt_app()
            source = args["source"]["path"]
            reader = self._open(source)
            total = len(reader.pages)
            dpi = int(args["dpi"])
            threshold = float(args["threshold"])
            scale = dpi / 72.0
            doc = pdfium.PdfDocument(source)
            blank: list[int] = []
            try:
                for index in range(total):
                    if context.is_cancelled():
                        raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                    page = doc[index]
                    textpage = page.get_textpage()
                    text = textpage.get_text_range()
                    textpage.close()
                    if text.strip():
                        page.close()
                        context.report_progress("remove_blank_pages", index + 1, total)
                        continue
                    bitmap = page.render(scale=scale)
                    image = QImage(
                        bytes(bitmap.buffer),
                        bitmap.width,
                        bitmap.height,
                        bitmap.stride,
                        QImage.Format.Format_BGR888,
                    )
                    width, height = image.width(), image.height()
                    step = 2 if width * height > 400_000 else 1
                    ink = 0
                    sampled = 0
                    for y in range(0, height, step):
                        for x in range(0, width, step):
                            color = image.pixelColor(x, y)
                            sampled += 1
                            if (color.red() + color.green() + color.blue()) / 3 < 245:
                                ink += 1
                    page.close()
                    if sampled and ink / sampled <= threshold:
                        blank.append(index + 1)
                    context.report_progress("remove_blank_pages", index + 1, total)
            finally:
                doc.close()
            writer = pypdf.PdfWriter()
            if args["dry_run"]:
                kept = list(range(1, total + 1))
                self._add_pages(writer, reader, kept)
            else:
                blank_set = set(blank)
                kept = [p for p in range(1, total + 1) if p not in blank_set]
                if not kept:
                    raise ToolError(ErrorCode.INVALID_PARAMS, "all pages are blank; nothing left to keep")
                self._add_pages(writer, reader, kept)
            self._copy_metadata(writer, reader)
            staged = self._write_staged(writer, staging, args["filename"])
            return {
                "staged_outputs": [staged],
                "blank_pages": blank,
                "kept_pages": kept,
                "dry_run": bool(args["dry_run"]),
            }

        if op == "filter_pages":
            import re

            source = args["source"]["path"]
            reader = self._open(source)
            flags = 0 if args["case_sensitive"] else re.IGNORECASE
            literal = args["keyword"] if args["regex"] else re.escape(args["keyword"])
            pattern = re.compile(literal, flags)
            candidates = list(args["pages"])
            doc = pdfium.PdfDocument(source)
            matched: list[int] = []
            try:
                for done, page_no in enumerate(candidates, start=1):
                    if context.is_cancelled():
                        raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                    page = doc[page_no - 1]
                    textpage = page.get_textpage()
                    text = textpage.get_text_range()
                    textpage.close()
                    page.close()
                    if pattern.search(text):
                        matched.append(page_no)
                    context.report_progress("filter_pages", done, len(candidates))
            finally:
                doc.close()
            matched_set = set(matched)
            if args["mode"] == "keep":
                kept = [p for p in candidates if p in matched_set]
            else:
                kept = [p for p in candidates if p not in matched_set]
            if not kept:
                raise ToolError(ErrorCode.INVALID_PARAMS, "no pages left after filtering")
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, kept)
            self._copy_metadata(writer, reader)
            staged = self._write_staged(writer, staging, args["filename"])
            return {"staged_outputs": [staged], "matched_pages": matched, "kept_pages": kept}

        if op == "scan_sensitive":
            import json
            import re

            source = args["source"]["path"]
            reader = self._open(source)
            flags = 0 if args["case_sensitive"] else re.IGNORECASE
            patterns: list[tuple[str, str, re.Pattern[str]]] = [
                ("keyword", kw, re.compile(re.escape(kw), flags)) for kw in args["keywords"]
            ]
            if args.get("regex"):
                patterns.append(("regex", args["regex"], re.compile(args["regex"], flags)))
            context_chars = int(args["context_chars"])
            total_pages = len(reader.pages)
            doc = pdfium.PdfDocument(source)
            matches: list[dict[str, Any]] = []
            try:
                for index in range(total_pages):
                    if context.is_cancelled():
                        raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                    page = doc[index]
                    textpage = page.get_textpage()
                    text = " ".join(textpage.get_text_range().split())
                    textpage.close()
                    page.close()
                    for kind, pattern_text, compiled in patterns:
                        for hit in compiled.finditer(text):
                            start = max(0, hit.start() - context_chars)
                            end = min(len(text), hit.end() + context_chars)
                            matches.append(
                                {
                                    "page": index + 1,
                                    "kind": kind,
                                    "pattern": pattern_text,
                                    "value": hit.group(0),
                                    "context": text[start:end],
                                }
                            )
                    context.report_progress("scan_sensitive", index + 1, total_pages)
            finally:
                doc.close()
            if args["include_metadata"]:
                for key, value in (reader.metadata or {}).items():
                    if value is None:
                        continue
                    text = " ".join(str(value).split())
                    for _kind, pattern_text, compiled in patterns:
                        for hit in compiled.finditer(text):
                            start = max(0, hit.start() - context_chars)
                            end = min(len(text), hit.end() + context_chars)
                            matches.append(
                                {
                                    "page": None,
                                    "kind": "metadata",
                                    "field": str(key),
                                    "pattern": pattern_text,
                                    "value": hit.group(0),
                                    "context": text[start:end],
                                }
                            )
            report = {
                "source": Path(source).name,
                "page_count": total_pages,
                "keywords": list(args["keywords"]),
                "regex": args.get("regex"),
                "total_matches": len(matches),
                "matched_pages": sorted({m["page"] for m in matches if m["page"] is not None}),
                "matches": matches,
            }
            filename = args.get("filename") or f"{Path(source).stem}_sensitive_scan.json"
            out_path = staging / filename
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "total_matches": len(matches),
                "matched_pages": report["matched_pages"],
            }

        if op == "stitch":
            from pypdf.generic import DecodedStreamObject, NameObject

            source = args["source"]["path"]
            reader = self._open(source)
            selected = list(args["pages"])
            gap = mm_to_pt(args["gap_mm"])
            direction = args["direction"]
            dims: list[tuple[float, float]] = []
            for page_no in selected:
                page = reader.pages[page_no - 1]
                mb = page.mediabox
                width_pt, height_pt = float(mb.width), float(mb.height)
                rotation = int(page.get("/Rotate", 0)) % 360
                dims.append((height_pt, width_pt) if rotation in (90, 270) else (width_pt, height_pt))
            if direction == "vertical":
                total_w = max(w for w, _h in dims)
                total_h = sum(h for _w, h in dims) + gap * (len(dims) - 1)
            else:
                total_w = sum(w for w, _h in dims) + gap * (len(dims) - 1)
                total_h = max(h for _w, h in dims)
            if total_w <= 0 or total_h <= 0 or total_w > 14400 or total_h > 14400:
                raise ToolError(
                    ErrorCode.INVALID_PARAMS,
                    "stitched page exceeds the 14400pt (200in) limit; reduce the page range",
                )
            writer = pypdf.PdfWriter()
            self._copy_metadata(writer, reader)
            canvas = writer.add_blank_page(width=total_w, height=total_h)
            if args["background"] == "black":
                bg = DecodedStreamObject()
                bg.set_data(
                    f"q 0 0 0 rg 0 0 {total_w:.2f} {total_h:.2f} re f Q".encode("ascii")
                )
                canvas[NameObject("/Contents")] = writer._add_object(bg)
            if direction == "vertical":
                y_cursor = total_h
                for idx, page_no in enumerate(selected):
                    w, h = dims[idx]
                    y = y_cursor - h
                    x = (total_w - w) / 2.0
                    src = reader.pages[page_no - 1]
                    canvas.merge_transformed_page(
                        src, _fit_transform(src, w, h, "contain", x, y), over=True
                    )
                    y_cursor = y - gap
                    context.report_progress("stitch", idx + 1, len(selected))
            else:
                x_cursor = 0.0
                for idx, page_no in enumerate(selected):
                    w, h = dims[idx]
                    x = x_cursor
                    y = (total_h - h) / 2.0
                    src = reader.pages[page_no - 1]
                    canvas.merge_transformed_page(
                        src, _fit_transform(src, w, h, "contain", x, y), over=True
                    )
                    x_cursor = x + w + gap
                    context.report_progress("stitch", idx + 1, len(selected))
            staged = self._write_staged(writer, staging, args["filename"])
            return {
                "staged_outputs": [staged],
                "pages_stitched": len(selected),
                "direction": direction,
                "width_pt": round(total_w, 2),
                "height_pt": round(total_h, 2),
            }

        if op == "replace_pages":
            source = args["source"]["path"]
            replacement = args["replacement"]["path"]
            reader = self._open(source)
            rep_reader = self._open(replacement)
            targets = list(args["pages"])
            sources = list(args["replacement_pages"])
            mapping = dict(zip(targets, sources))
            writer = pypdf.PdfWriter()
            for page_no in range(1, len(reader.pages) + 1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                if page_no in mapping:
                    writer.add_page(rep_reader.pages[mapping[page_no] - 1])
                else:
                    writer.add_page(reader.pages[page_no - 1])
                context.report_progress("replace_pages", page_no, len(reader.pages))
            self._copy_metadata(writer, reader)
            staged = self._write_staged(writer, staging, args["filename"])
            return {
                "staged_outputs": [staged],
                "replaced_pages": targets,
                "replacement_pages": sources,
            }

        if op == "extract_attachments":
            import zipfile

            source = args["source"]["path"]
            reader = self._open(source)
            filename = args.get("filename") or f"{Path(source).stem}_attachments.zip"
            out_path = staging / filename
            attachments = reader.attachments or {}
            count = 0
            with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for name, items in attachments.items():
                    for idx, data in enumerate(items):
                        entry = name if len(items) == 1 else f"{idx + 1}_{name}"
                        zf.writestr(entry, data)
                        count += 1
            context.report_progress("extract_attachments", 1, 1)
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "attachment_count": count,
            }

        if op == "add_attachments":
            source = args["source"]["path"]
            reader = self._open(source)
            writer = pypdf.PdfWriter(clone_from=reader)
            names: list[str] = []
            for file_path in args["files"]:
                path = Path(file_path)
                writer.add_attachment(path.name, path.read_bytes())
                names.append(path.name)
            staged = self._write_staged(writer, staging, args["filename"])
            return {"staged_outputs": [staged], "attached": names}

        if op == "list_fonts":
            import json

            source = args["source"]["path"]
            reader = self._open(source)
            total_pages = len(reader.pages)
            font_list = _collect_font_info(reader)
            report = {
                "source": Path(source).name,
                "page_count": total_pages,
                "font_count": len(font_list),
                "non_embedded": sorted({f["base_font"] for f in font_list if not f["embedded"]}),
                "fonts": font_list,
            }
            filename = args.get("filename") or f"{Path(source).stem}_fonts.json"
            out_path = staging / filename
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            context.report_progress("list_fonts", total_pages, total_pages)
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "font_count": len(font_list),
                "non_embedded_count": len(report["non_embedded"]),
            }

        if op == "header_footer":
            import datetime

            from PySide6.QtGui import QColor, QPainter

            _ensure_qt_app()
            color = QColor(args["color"])
            if not color.isValid():
                raise ToolError(ErrorCode.INVALID_PARAMS, f"invalid color: {args['color']}")
            source = args["source"]["path"]
            reader = self._open(source)
            total_pages = len(reader.pages)
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, total_pages + 1)))
            self._copy_metadata(writer, reader)
            title = str(reader.metadata.title or "") if reader.metadata else ""
            title = title or Path(source).stem
            today = datetime.date.today().isoformat()
            margin = mm_to_pt(args["margin_mm"])
            alignment = args["alignment"]
            odd_even = bool(args["odd_even_different"])
            font = _content_font(int(args["font_size"]))
            header_pages: list[int] = []
            footer_pages: list[int] = []
            selected = list(args["pages"])
            for idx, page_no in enumerate(selected, start=1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                use_even = odd_even and page_no % 2 == 0
                header_tpl = args.get("even_header_text") if use_even else args.get("header_text")
                footer_tpl = args.get("even_footer_text") if use_even else args.get("footer_text")
                values = {"page": page_no, "total": total_pages, "title": title, "date": today}
                try:
                    header_text = (header_tpl or "").format(**values)
                    footer_text = (footer_tpl or "").format(**values)
                except (KeyError, ValueError) as exc:
                    raise ToolError(ErrorCode.INVALID_PARAMS, f"invalid header/footer template: {exc}") from exc
                if not (header_text or footer_text):
                    continue
                page = writer.pages[page_no - 1]
                mb = page.mediabox
                width_pt, height_pt = float(mb.width), float(mb.height)
                rotation = int(page.get("/Rotate", 0)) % 360
                disp_w, disp_h = (height_pt, width_pt) if rotation in (90, 270) else (width_pt, height_pt)

                def draw(
                    painter,
                    width,
                    height,
                    disp_w=disp_w,
                    disp_h=disp_h,
                    rotation=rotation,
                    header_text=header_text,
                    footer_text=footer_text,
                ):
                    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
                    painter.translate(width / 2.0, height / 2.0)
                    if rotation:
                        painter.rotate(-rotation)
                    if header_text:
                        _draw_margin_text(
                            painter, disp_w, disp_h, f"top_{alignment}", margin, header_text, font, color
                        )
                    if footer_text:
                        _draw_margin_text(
                            painter, disp_w, disp_h, f"bottom_{alignment}", margin, footer_text, font, color
                        )

                overlay_path = staging / f".overlay-hf-{page_no}.pdf"
                _make_overlay(overlay_path, width_pt, height_pt, draw)
                overlay_page = pypdf.PdfReader(str(overlay_path)).pages[0]
                page.merge_page(overlay_page, over=True)
                if header_text:
                    header_pages.append(page_no)
                if footer_text:
                    footer_pages.append(page_no)
                context.report_progress("header_footer", idx, len(selected))
            staged = self._write_staged(writer, staging, args["filename"])
            return {
                "staged_outputs": [staged],
                "header_pages": header_pages,
                "footer_pages": footer_pages,
            }

        if op == "to_tiff":
            from PySide6.QtGui import QImage

            source = args["source"]["path"]
            fmt = args["format"]
            doc = pdfium.PdfDocument(source)
            images: list[tuple[int, object]] = []
            try:
                for idx, page_no in enumerate(args["pages"], start=1):
                    if context.is_cancelled():
                        raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                    page = doc[page_no - 1]
                    try:
                        bitmap = page.render(scale=args["dpi"] / 72.0)
                        data = bytes(bitmap.buffer)
                        image = QImage(
                            data, bitmap.width, bitmap.height, bitmap.stride, QImage.Format.Format_BGR888
                        ).copy()
                        if args["grayscale"]:
                            image = image.convertToFormat(QImage.Format.Format_Grayscale8)
                        images.append((page_no, image))
                    finally:
                        page.close()
                    context.report_progress("to_tiff", idx, len(args["pages"]))
            finally:
                doc.close()

            single_tiff = fmt == "tiff" and args["multi_page"]
            outputs = []
            if single_tiff:
                frames = [_qimage_to_tiff_raw(img) for _page_no, img in images]
                filename = args["filename"]
                out_path = staging / filename
                _write_multipage_tiff(out_path, frames, args["dpi"], args["compression"])
                outputs.append(
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": len(frames)}
                )
            else:
                prefix = Path(args["filename"]).stem
                for page_no, image in images:
                    filename = f"{prefix}_p{page_no:03d}.{fmt}"
                    out_path = staging / filename
                    if fmt == "tiff":
                        _write_multipage_tiff(
                            out_path, [_qimage_to_tiff_raw(image)], args["dpi"], args["compression"]
                        )
                    elif not image.save(str(out_path), "BMP"):
                        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "BMP encoder unavailable")
                    outputs.append(
                        {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                    )
            return {
                "staged_outputs": outputs,
                "image_count": len(outputs),
                "page_count": len(images),
                "dpi": args["dpi"],
                "format": fmt,
                "multi_page": single_tiff,
            }

        if op == "structure_report":
            import json

            source = args["source"]["path"]
            reader = pypdf.PdfReader(source, strict=False)
            if reader.is_encrypted:
                if not reader.decrypt(args.get("password") or ""):
                    raise ToolError(
                        ErrorCode.PDF_ENCRYPTED_PASSWORD_REQUIRED,
                        "incorrect password or unsupported encryption",
                    )
            total_pages = len(reader.pages)
            meta = {str(k): str(v) for k, v in (reader.metadata or {}).items() if v is not None}
            encryption = None
            if reader.is_encrypted:
                enc = reader.trailer.get("/Encrypt")
                enc = enc.get_object() if enc is not None and hasattr(enc, "get_object") else enc
                if isinstance(enc, dict):
                    v = int(enc.get("/V", 0))
                    r = int(enc.get("/R", 0))
                    algorithm = {
                        5: "AES-256" if r >= 6 else "AES-256 (R5)",
                        4: "AES-128",
                        2: "RC4-128" if r >= 3 else "RC4-40",
                        1: "RC4-40",
                    }.get(v, f"unknown (V{v}/R{r})")
                    p = int(enc.get("/P", 0))
                    encryption = {
                        "filter": str(enc.get("/Filter", "/Standard")).lstrip("/"),
                        "algorithm": algorithm,
                        "V": v,
                        "R": r,
                        "key_length_bits": int(enc.get("/Length", 0) or 0),
                        "permissions_value": p,
                        "permissions": {
                            "print": bool(p & 4),
                            "modify": bool(p & 8),
                            "extract": bool(p & 16),
                            "annotate": bool(p & 32),
                            "fill_forms": bool(p & 256),
                            "accessibility": bool(p & 512),
                            "assemble": bool(p & 1024),
                            "print_high_res": bool(p & 2048),
                        },
                        "encrypt_metadata": bool(enc.get("/EncryptMetadata", True)),
                    }
            pages = []
            sizes: dict[str, int] = {}
            rotations: dict[int, int] = {}
            link_count = 0
            for page_no, page in enumerate(reader.pages, start=1):
                mb = page.mediabox
                w, h = round(float(mb.width), 2), round(float(mb.height), 2)
                rot = int(page.get("/Rotate", 0)) % 360
                sizes[f"{w}x{h}"] = sizes.get(f"{w}x{h}", 0) + 1
                rotations[rot] = rotations.get(rot, 0) + 1
                annots = page.get("/Annots")
                if annots is not None:
                    annots = annots.get_object() if hasattr(annots, "get_object") else annots
                    if isinstance(annots, list):
                        for annot in annots:
                            a = annot.get_object() if hasattr(annot, "get_object") else annot
                            if str(a.get("/Subtype", "")).lstrip("/") == "Link":
                                link_count += 1
                pages.append({"page": page_no, "width_pt": w, "height_pt": h, "rotation": rot})
            fonts = _collect_font_info(reader)
            fields = reader.get_fields() or {}
            root = reader.trailer.get("/Root")
            root = root.get_object() if root is not None and hasattr(root, "get_object") else root
            acroform = root.get("/AcroForm") if isinstance(root, dict) else None
            acroform = acroform.get_object() if acroform is not None and hasattr(acroform, "get_object") else acroform
            report = {
                "source": Path(source).name,
                "size_bytes": Path(source).stat().st_size,
                "pdf_version": reader.pdf_header,
                "object_count": int(reader.trailer.get("/Size", 0)),
                "page_count": total_pages,
                "page_sizes_summary": sizes,
                "page_rotations": rotations,
                "pages": pages,
                "metadata": meta,
                "has_xmp": bool(isinstance(root, dict) and "/Metadata" in root),
                "encrypted": bool(reader.is_encrypted),
                "encryption": encryption,
                "bookmark_count": len(reader.outline),
                "form_field_count": len(fields),
                "has_xfa": bool(isinstance(acroform, dict) and "/XFA" in acroform),
                "attachment_count": len(reader.attachments),
                "font_count": len(fonts),
                "non_embedded_fonts": sorted({f["base_font"] for f in fonts if not f["embedded"]}),
                "fonts": fonts,
                "link_count": link_count,
            }
            filename = args["filename"]
            out_path = staging / filename
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            context.report_progress("structure_report", total_pages, total_pages)
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "page_count": total_pages,
                "font_count": len(fonts),
                "attachment_count": len(reader.attachments),
                "link_count": link_count,
                "encrypted": bool(reader.is_encrypted),
                "encryption_algorithm": encryption["algorithm"] if encryption else None,
            }

        if op == "hash":
            import datetime
            import hashlib
            import json

            source = args["source"]["path"]
            digest = hashlib.sha256()
            with open(source, "rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            sha = digest.hexdigest()
            expected = args.get("expected_sha256")
            match = None if expected is None else (sha == expected)
            reader = self._open(source)
            report = {
                "source": Path(source).name,
                "sha256": sha,
                "size_bytes": Path(source).stat().st_size,
                "pdf_version": reader.pdf_header,
                "page_count": len(reader.pages),
                "expected_sha256": expected,
                "match": match,
                "integrity": "unchecked" if match is None else ("verified" if match else "mismatch"),
                "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            }
            filename = args["filename"]
            out_path = staging / filename
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            context.report_progress("hash", 1, 1)
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "sha256": sha,
                "expected_sha256": expected,
                "match": match,
                "integrity": report["integrity"],
            }

        if op == "cover_image":
            from PySide6.QtCore import Qt
            from PySide6.QtGui import QImage

            source = args["source"]["path"]
            doc = pdfium.PdfDocument(source)
            try:
                page = doc[args["page"] - 1]
                try:
                    bitmap = page.render(scale=args["dpi"] / 72.0)
                    data = bytes(bitmap.buffer)
                    image = QImage(
                        data, bitmap.width, bitmap.height, bitmap.stride, QImage.Format.Format_BGR888
                    ).copy()
                finally:
                    page.close()
            finally:
                doc.close()
            if args["grayscale"]:
                image = image.convertToFormat(QImage.Format.Format_Grayscale8)
            scaled = image.scaledToWidth(int(args["width_px"]), Qt.TransformationMode.SmoothTransformation)
            filename = args["filename"]
            out_path = staging / filename
            fmt = "JPEG" if args["format"] == "jpg" else "PNG"
            if not scaled.save(str(out_path), fmt, int(args["quality"])):
                raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, f"image encoder unavailable: {fmt}")
            context.report_progress("cover_image", 1, 1)
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "width": scaled.width(),
                "height": scaled.height(),
                "page": args["page"],
                "dpi": args["dpi"],
            }

        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, f"operation not supported: {op}")

    def verify(
        self,
        output_path: str,
        expected_pages: int | None,
        password: str | None = None,
        expect_encrypted: bool = False,
    ) -> Mapping[str, Any]:
        """Independent verification via PDFium; never trust the writing parser alone."""
        report: dict[str, Any] = {"verifier": "pypdfium2"}
        if expect_encrypted:
            if not password:
                raise ToolError(ErrorCode.OUTPUT_VALIDATION_FAILED, "missing password for encrypted verification")
            try:
                reader = pypdf.PdfReader(output_path, strict=False)
                encrypted = bool(reader.is_encrypted)
                decrypted_ok = bool(reader.decrypt(password)) if encrypted else False
                enc_dict = reader.trailer["/Encrypt"].get_object() if encrypted else {}
                algorithm = str(enc_dict.get("/Filter", "unknown"))
                # Verify that opening without a password fails
                no_password_blocked = False
                try:
                    pdfium.PdfDocument(output_path).close()
                except Exception:
                    no_password_blocked = True
            except Exception as exc:
                raise ToolError(
                    ErrorCode.OUTPUT_VALIDATION_FAILED,
                    "encrypted output verification failed",
                ) from exc
            if not (encrypted and decrypted_ok and no_password_blocked):
                raise ToolError(
                    ErrorCode.OUTPUT_VALIDATION_FAILED,
                    "encrypted output failed password protection check",
                )
            report.update(
                {
                    "encrypted": True,
                    "password_required": no_password_blocked,
                    "algorithm": algorithm,
                }
            )
        try:
            doc = pdfium.PdfDocument(output_path, password=password)
            actual_pages = len(doc)
            page_sizes = []
            for i in range(actual_pages):
                page = doc[i]
                page_sizes.append({"width": page.get_width(), "height": page.get_height()})
                page.close()
            doc.close()
        except Exception as exc:
            raise ToolError(
                ErrorCode.OUTPUT_VALIDATION_FAILED,
                "independent PDFium verification failed",
            ) from exc

        if expected_pages is not None and actual_pages != expected_pages:
            raise ToolError(
                ErrorCode.OUTPUT_VALIDATION_FAILED,
                f"expected {expected_pages} pages, PDFium found {actual_pages}",
            )
        report.update({"page_count": actual_pages, "page_sizes": page_sizes})
        return report
