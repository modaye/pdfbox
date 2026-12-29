"""Z-08 / C-15 / S-07 / I-05: compression presets, image extraction, sanitize, multi-page TIFF."""
from __future__ import annotations

import struct
import zipfile
from pathlib import Path

import pypdf
import pypdfium2 as pdfium
import pytest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    TextStringObject,
)

from pdf_toolbox.application.invoker import ToolInvoker
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.tools import build_registry


def _invoker() -> ToolInvoker:
    return ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))


def _out(tmp_path: Path) -> Path:
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    return out


def _params(sample_pdf: Path, out_dir: Path, **extra):
    return {
        "source": {"path": str(sample_pdf)},
        "output": {"directory": str(out_dir), "conflict": "auto_rename"},
        **extra,
    }


def _texts(path: str | Path) -> list[str]:
    reader = pypdf.PdfReader(str(path))
    return [" ".join((p.extract_text() or "").split()) for p in reader.pages]


def _render(path: str | Path, page_index: int = 0) -> QImage:
    doc = pdfium.PdfDocument(str(path))
    try:
        page = doc[page_index]
        bitmap = page.render(scale=1.0)
        image = QImage(
            bytes(bitmap.buffer), bitmap.width, bitmap.height, bitmap.stride,
            QImage.Format.Format_BGR888,
        ).copy()
        page.close()
        return image
    finally:
        doc.close()


def _make_image(path: Path, width: int, height: int, color: str) -> Path:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor(color))
    assert image.save(str(path))
    return path


def _make_gradient(path: Path, width: int, height: int) -> Path:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    painter = QPainter(image)
    gradient = QLinearGradient(0, 0, width, height)
    gradient.setColorAt(0.0, QColor("#1e3a8a"))
    gradient.setColorAt(0.5, QColor("#f59e0b"))
    gradient.setColorAt(1.0, QColor("#dc2626"))
    painter.fillRect(QRectF(0, 0, width, height), gradient)
    painter.end()
    assert image.save(str(path))
    return path


def _image_heavy_pdf(tmp_path: Path, pages: int = 3) -> Path:
    images = [_make_gradient(tmp_path / f"g{i}.png", 1400, 1900) for i in range(pages)]
    out = tmp_path / "src"
    out.mkdir(exist_ok=True)
    res = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(p) for p in images],
            "page_size": "a4",
            "fit": "cover",
            "margin_mm": 0,
            "output": {"directory": str(out), "conflict": "auto_rename"},
            "filename": "heavy.pdf",
        },
    )
    return Path(res.artifacts[0].path)


# ---- Z-08 compress presets ---------------------------------------------

def test_compress_preset_web_reduces_image_heavy_pdf(tmp_path: Path):
    heavy = _image_heavy_pdf(tmp_path, pages=3)
    before = heavy.stat().st_size
    res = _invoker().invoke(
        "pdf.compress_preset",
        {
            "source": {"path": str(heavy)},
            "preset": "web",
            "output": {"directory": str(_out(tmp_path)), "conflict": "auto_rename"},
        },
    )
    after = Path(res.artifacts[0].path).stat().st_size
    assert res.artifacts[0].page_count == 3
    assert res.payload["preset"] == "web"
    assert res.payload["mode"] == "lossy"
    assert res.payload["dpi"] == 96 and res.payload["quality"] == 55
    assert after < before
    assert res.payload["output_bytes"] == after
    assert res.payload["ratio"] == round(after / before, 4) < 1.0


def test_compress_preset_print_lossless_keeps_text(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.compress_preset", _params(sample_pdf, _out(tmp_path), preset="print")
    )
    assert res.payload["preset"] == "print"
    assert res.payload["mode"] == "lossless"
    assert res.payload["dpi"] is None and res.payload["quality"] is None
    assert res.artifacts[0].page_count == 6
    texts = _texts(res.artifacts[0].path)
    assert "SAMPLE_TOKEN_001" in texts[0]
    assert "SAMPLE_TOKEN_006" in texts[5]


def test_compress_preset_email_grayscale(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.compress_preset",
        _params(sample_pdf, _out(tmp_path), preset="email", grayscale=True),
    )
    assert res.payload["mode"] == "lossy"
    assert res.payload["dpi"] == 150 and res.payload["quality"] == 65
    assert res.payload["grayscale"] is True
    image = _render(res.artifacts[0].path, 0)
    gray = 0
    total = 0
    for y in range(0, image.height(), 9):
        for x in range(0, image.width(), 9):
            color = image.pixelColor(x, y)
            total += 1
            if abs(color.red() - color.green()) <= 2 and abs(color.green() - color.blue()) <= 2:
                gray += 1
    assert gray == total


def test_compress_preset_rejects_unknown(sample_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.compress_preset", _params(sample_pdf, _out(tmp_path), preset="ultra"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- C-15 extract images ------------------------------------------------

def _two_image_pdf(tmp_path: Path) -> Path:
    red = _make_image(tmp_path / "red.png", 120, 80, "#ff0000")
    green = _make_image(tmp_path / "green.jpg", 120, 80, "#00ff00")
    out = tmp_path / "img_src"
    out.mkdir(exist_ok=True)
    res = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(red), str(green)],
            "page_size": "a4",
            "fit": "contain",
            "output": {"directory": str(out), "conflict": "auto_rename"},
            "filename": "two.pdf",
        },
    )
    return Path(res.artifacts[0].path)


def test_extract_images_exports_entries(tmp_path: Path):
    pdf = _two_image_pdf(tmp_path)
    res = _invoker().invoke(
        "pdf.extract_images",
        {
            "source": {"path": str(pdf)},
            "output": {"directory": str(_out(tmp_path)), "conflict": "auto_rename"},
        },
    )
    artifact = res.artifacts[0]
    assert artifact.media_type == "application/zip"
    assert Path(artifact.path).name.endswith("_images.zip")
    assert res.payload["image_count"] == 2
    assert res.payload["skipped_images"] == 0
    with zipfile.ZipFile(artifact.path) as zf:
        names = zf.namelist()
        assert names == ["page001_img01.jpg", "page002_img01.jpg"]
        first = QImage.fromData(zf.read(names[0]))
        second = QImage.fromData(zf.read(names[1]))
        assert first.pixelColor(60, 40).red() > 200 and first.pixelColor(60, 40).green() < 60
        assert second.pixelColor(60, 40).green() > 200 and second.pixelColor(60, 40).red() < 60


def test_extract_images_dedupe_and_min_pixels(tmp_path: Path):
    out = _out(tmp_path)
    red = _make_image(tmp_path / "red.png", 120, 80, "#ff0000")
    src = tmp_path / "dup_src"
    src.mkdir(exist_ok=True)
    pdf = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(red), str(red)],
            "page_size": "a4",
            "output": {"directory": str(src), "conflict": "auto_rename"},
            "filename": "dup.pdf",
        },
    ).artifacts[0].path
    deduped = _invoker().invoke(
        "pdf.extract_images",
        {
            "source": {"path": pdf},
            "dedupe": True,
            "output": {"directory": str(out), "conflict": "auto_rename"},
            "filename": "deduped.zip",
        },
    )
    assert deduped.payload["image_count"] == 1
    all_copies = _invoker().invoke(
        "pdf.extract_images",
        {
            "source": {"path": pdf},
            "dedupe": False,
            "output": {"directory": str(out), "conflict": "auto_rename"},
            "filename": "all.zip",
        },
    )
    assert all_copies.payload["image_count"] == 2
    filtered = _invoker().invoke(
        "pdf.extract_images",
        {
            "source": {"path": pdf},
            "min_pixels": 1_000_000,
            "output": {"directory": str(out), "conflict": "auto_rename"},
            "filename": "small.zip",
        },
    )
    assert filtered.payload["image_count"] == 0


def test_extract_images_text_pdf_yields_empty_zip(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke("pdf.extract_images", _params(sample_pdf, _out(tmp_path)))
    assert res.payload["image_count"] == 0
    with zipfile.ZipFile(res.artifacts[0].path) as zf:
        assert zf.namelist() == []


# ---- S-07 / S-20 / M-16 sanitize ---------------------------------------

def _dirty_pdf(tmp_path: Path, sample_pdf: Path) -> Path:
    reader = pypdf.PdfReader(str(sample_pdf))
    writer = pypdf.PdfWriter()
    for page in reader.pages[:2]:
        writer.add_page(page)
    writer.add_metadata({"/Title": "Secret Title", "/Author": "Secret Author"})
    writer.add_js("app.alert('hello');")
    writer.add_attachment("secret.txt", b"top secret")
    xmp = DecodedStreamObject()
    xmp.set_data(b"<x:xmpmeta xmlns:x='adobe:ns:meta/'></x:xmpmeta>")
    xmp[NameObject("/Type")] = NameObject("/Metadata")
    xmp[NameObject("/Subtype")] = NameObject("/XML")
    writer._root_object[NameObject("/Metadata")] = writer._add_object(xmp)
    page0 = writer.pages[0]
    thumb = DecodedStreamObject()
    thumb.set_data(b"\x00" * 12)
    page0[NameObject("/Thumb")] = writer._add_object(thumb)
    link = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Rect"): ArrayObject(
                [FloatObject(0), FloatObject(0), FloatObject(50), FloatObject(20)]
            ),
            NameObject("/A"): DictionaryObject(
                {
                    NameObject("/S"): NameObject("/URI"),
                    NameObject("/URI"): TextStringObject("https://example.com"),
                }
            ),
        }
    )
    page0[NameObject("/Annots")] = ArrayObject([writer._add_object(link)])
    path = tmp_path / "dirty.pdf"
    with open(path, "wb") as fh:
        writer.write(fh)
    return path


def test_sanitize_removes_all_traces(tmp_path: Path, sample_pdf: Path):
    dirty = _dirty_pdf(tmp_path, sample_pdf)
    dirty_reader = pypdf.PdfReader(str(dirty))
    assert dirty_reader.metadata.get("/Title") == "Secret Title"
    assert len(dirty_reader.attachments) == 1
    assert "/Metadata" in dirty_reader.trailer["/Root"]
    assert "/Thumb" in dirty_reader.pages[0]

    res = _invoker().invoke(
        "pdf.sanitize",
        _params(dirty, _out(tmp_path), remove_links=True),
    )
    assert res.payload["removed_links"] == 1
    assert res.payload["remove_metadata"] is True
    assert res.artifacts[0].page_count == 2
    out = Path(res.artifacts[0].path)
    reader = pypdf.PdfReader(str(out))
    assert not reader.metadata
    root = reader.trailer["/Root"]
    assert "/Metadata" not in root
    assert "/OpenAction" not in root
    assert "/AF" not in root
    names = root.get("/Names")
    if names is not None:
        names_obj = names.get_object()
        assert "/JavaScript" not in names_obj
        assert "/EmbeddedFiles" not in names_obj
    assert reader.attachments == {}
    page0 = reader.pages[0]
    assert "/Thumb" not in page0
    assert "/Annots" not in page0
    assert "SAMPLE_TOKEN_001" in (reader.pages[0].extract_text() or "")
    assert "SAMPLE_TOKEN_002" in (reader.pages[1].extract_text() or "")


def test_sanitize_can_keep_metadata_and_links(tmp_path: Path, sample_pdf: Path):
    dirty = _dirty_pdf(tmp_path, sample_pdf)
    res = _invoker().invoke(
        "pdf.sanitize",
        _params(
            dirty, _out(tmp_path),
            remove_metadata=False, remove_xmp=False, remove_links=False,
        ),
    )
    assert res.payload["removed_links"] == 0
    out = Path(res.artifacts[0].path)
    reader = pypdf.PdfReader(str(out))
    assert reader.metadata.get("/Title") == "Secret Title"
    root = reader.trailer["/Root"]
    assert "/Metadata" in root
    assert "/OpenAction" not in root
    assert "/JavaScript" not in (root.get("/Names").get_object() if root.get("/Names") else {})
    assert reader.attachments == {}
    assert "/Annots" in reader.pages[0]
    assert "/Thumb" not in reader.pages[0]


# ---- I-05 multi-page TIFF ----------------------------------------------

def _write_multipage_tiff(path: Path, frames: list[tuple[int, int, bytes]]) -> Path:
    count = len(frames)
    ifd_size = 2 + 10 * 12 + 4
    bases: list[int] = []
    offset = 8
    for w, h, data in frames:
        bases.append(offset)
        offset += ifd_size + 6 + len(data)
    out = bytearray(b"II" + struct.pack("<HI", 42, 8))
    for i, (w, h, data) in enumerate(frames):
        base = bases[i]
        bits_off = base + ifd_size
        pixel_off = bits_off + 6
        nxt = bases[i + 1] if i + 1 < count else 0

        def entry(tag: int, typ: int, n: int, value: bytes) -> bytes:
            return struct.pack("<HHI", tag, typ, n) + value

        entries = [
            entry(256, 4, 1, struct.pack("<I", w)),
            entry(257, 4, 1, struct.pack("<I", h)),
            entry(258, 3, 3, struct.pack("<I", bits_off)),
            entry(259, 3, 1, struct.pack("<HH", 1, 0)),
            entry(262, 3, 1, struct.pack("<HH", 2, 0)),
            entry(273, 4, 1, struct.pack("<I", pixel_off)),
            entry(277, 3, 1, struct.pack("<HH", 3, 0)),
            entry(278, 4, 1, struct.pack("<I", h)),
            entry(279, 4, 1, struct.pack("<I", len(data))),
            entry(284, 3, 1, struct.pack("<HH", 1, 0)),
        ]
        out += struct.pack("<H", len(entries)) + b"".join(entries) + struct.pack("<I", nxt)
        out += struct.pack("<HHH", 8, 8, 8) + data
    path.write_bytes(bytes(out))
    return path


def test_from_images_multipage_tiff_expands_every_frame(tmp_path: Path):
    tiff = _write_multipage_tiff(
        tmp_path / "multi.tif",
        [
            (2, 2, bytes([255, 0, 0] * 4)),
            (2, 2, bytes([0, 255, 0] * 4)),
            (2, 2, bytes([0, 0, 255] * 4)),
        ],
    )
    out = tmp_path / "tiff_out"
    out.mkdir(exist_ok=True)
    res = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(tiff)],
            "page_size": "a4",
            "fit": "stretch",
            "margin_mm": 0,
            "output": {"directory": str(out), "conflict": "auto_rename"},
            "filename": "tiff.pdf",
        },
    )
    assert res.artifacts[0].page_count == 3
    assert res.payload["image_count"] == 3
    colors = [_render(res.artifacts[0].path, i).pixelColor(297, 421) for i in range(3)]
    assert colors[0].red() > 200 and colors[0].green() < 60 and colors[0].blue() < 60
    assert colors[1].green() > 200 and colors[1].red() < 60 and colors[1].blue() < 60
    assert colors[2].blue() > 200 and colors[2].red() < 60 and colors[2].green() < 60


def test_from_images_mixes_single_and_multipage_sources(tmp_path: Path):
    png = _make_image(tmp_path / "one.png", 40, 40, "#ff0000")
    tiff = _write_multipage_tiff(
        tmp_path / "two.tif",
        [(2, 2, bytes([0, 255, 0] * 4)), (2, 2, bytes([0, 0, 255] * 4))],
    )
    out = tmp_path / "mix_out"
    out.mkdir(exist_ok=True)
    res = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(png), str(tiff)],
            "page_size": "a4",
            "output": {"directory": str(out), "conflict": "auto_rename"},
            "filename": "mix.pdf",
        },
    )
    assert res.artifacts[0].page_count == 3
    assert res.payload["image_count"] == 3
