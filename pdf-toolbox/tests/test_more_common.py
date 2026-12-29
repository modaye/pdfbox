"""P-21 / P-26 / M-10 / M-04: stitch, replace pages, attachments, font list."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pypdf
import pypdfium2 as pdfium
import pytest
from PySide6.QtGui import QImage

from corpus.generate import make_pdf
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


def _sizes(path: str | Path) -> list[tuple[float, float]]:
    doc = pdfium.PdfDocument(str(path))
    try:
        sizes = []
        for i in range(len(doc)):
            page = doc[i]
            sizes.append((round(page.get_width(), 1), round(page.get_height(), 1)))
            page.close()
        return sizes
    finally:
        doc.close()


# ---- P-21 stitch --------------------------------------------------------

def test_stitch_vertical_pages_into_long_page(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.stitch",
        _params(sample_pdf, _out(tmp_path), direction="vertical", ranges="1-3", gap_mm=0),
    )
    assert res.artifacts[0].page_count == 1
    assert res.payload["pages_stitched"] == 3
    assert res.payload["direction"] == "vertical"
    assert res.payload["width_pt"] == 595.0
    assert res.payload["height_pt"] == 2526.0
    assert _sizes(res.artifacts[0].path) == [(595.0, 2526.0)]
    text = _texts(res.artifacts[0].path)[0]
    for token in ("SAMPLE_TOKEN_001", "SAMPLE_TOKEN_002", "SAMPLE_TOKEN_003"):
        assert token in text
    assert "SAMPLE_TOKEN_004" not in text


def test_stitch_horizontal_with_gap_and_background(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    white = _invoker().invoke(
        "pdf.stitch",
        _params(sample_pdf, out, direction="horizontal", ranges="1-2", gap_mm=10, filename="white.pdf"),
    )
    expected_w = round(595.0 * 2 + 10 * 72 / 25.4, 2)
    assert white.payload["width_pt"] == expected_w
    assert white.payload["height_pt"] == 842.0
    w, h = _sizes(white.artifacts[0].path)[0]
    assert abs(w - expected_w) <= 0.2 and abs(h - 842.0) <= 0.2

    black = _invoker().invoke(
        "pdf.stitch",
        _params(
            sample_pdf, out, direction="vertical", ranges="1-2", gap_mm=10,
            background="black", filename="black.pdf",
        ),
    )
    image = _render(black.artifacts[0].path, 0)
    gap_y = int(842 + (10 * 72 / 25.4) / 2)
    gap_pixel = image.pixelColor(297, gap_y)
    assert gap_pixel.red() < 30 and gap_pixel.green() < 30 and gap_pixel.blue() < 30
    white_image = _render(white.artifacts[0].path, 0)
    # The horizontal gap sits between x=595 and x=595+28pt
    gap_pixel_white = white_image.pixelColor(int(595 + (10 * 72 / 25.4) / 2), 421)
    assert gap_pixel_white.red() > 240 and gap_pixel_white.green() > 240


def test_stitch_rejects_invalid_ranges(sample_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.stitch", _params(sample_pdf, _out(tmp_path), ranges="1-30"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-26 replace pages -------------------------------------------------

def test_replace_pages_range(sample_pdf: Path, tmp_path: Path):
    replacement = make_pdf(tmp_path / "replacement.pdf", ["NEW_ALPHA", "NEW_BETA"])
    res = _invoker().invoke(
        "pdf.replace_pages",
        {
            "source": {"path": str(sample_pdf)},
            "replacement": {"path": str(replacement)},
            "ranges": "2-3",
            "output": {"directory": str(_out(tmp_path)), "conflict": "auto_rename"},
        },
    )
    assert res.artifacts[0].page_count == 6
    assert res.payload["replaced_pages"] == [2, 3]
    assert res.payload["replacement_pages"] == [1, 2]
    texts = _texts(res.artifacts[0].path)
    assert "SAMPLE_TOKEN_001" in texts[0]
    assert texts[1] == "NEW_ALPHA"
    assert texts[2] == "NEW_BETA"
    assert "SAMPLE_TOKEN_004" in texts[3]
    assert "SAMPLE_TOKEN_006" in texts[5]


def test_replace_pages_with_explicit_replacement_ranges(sample_pdf: Path, tmp_path: Path):
    replacement = make_pdf(tmp_path / "replacement.pdf", ["NEW_ALPHA", "NEW_BETA"])
    res = _invoker().invoke(
        "pdf.replace_pages",
        {
            "source": {"path": str(sample_pdf)},
            "replacement": {"path": str(replacement)},
            "ranges": "5",
            "replacement_ranges": "2",
            "output": {"directory": str(_out(tmp_path)), "conflict": "auto_rename"},
        },
    )
    texts = _texts(res.artifacts[0].path)
    assert texts[4] == "NEW_BETA"
    assert "SAMPLE_TOKEN_005" not in texts[4]


def test_replace_pages_count_mismatch_and_missing_replacement(sample_pdf: Path, tmp_path: Path):
    one_page = make_pdf(tmp_path / "one.pdf", ["ONLY_ONE"])
    out = _out(tmp_path)
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.replace_pages",
            {
                "source": {"path": str(sample_pdf)},
                "replacement": {"path": str(one_page)},
                "ranges": "1-2",
                "output": {"directory": str(out), "conflict": "auto_rename"},
            },
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.replace_pages",
            {
                "source": {"path": str(sample_pdf)},
                "replacement": {"path": str(tmp_path / "missing.pdf")},
                "ranges": "1",
                "output": {"directory": str(out), "conflict": "auto_rename"},
            },
        )
    assert exc.value.code == ErrorCode.INPUT_NOT_FOUND


# ---- M-10 attachments ---------------------------------------------------

def test_add_then_extract_attachments(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    notes = tmp_path / "notes.txt"
    notes.write_bytes(b"hello attachment")
    data = tmp_path / "data.bin"
    data.write_bytes(b"\x00\x01\x02\x03")
    added = _invoker().invoke(
        "pdf.add_attachments",
        _params(sample_pdf, out, files=[str(notes), str(data)]),
    )
    assert added.payload["attached"] == ["notes.txt", "data.bin"]
    assert added.artifacts[0].page_count == 6
    attached_path = Path(added.artifacts[0].path)
    reader = pypdf.PdfReader(str(attached_path))
    assert set(reader.attachments.keys()) == {"notes.txt", "data.bin"}
    assert reader.attachments["notes.txt"][0] == b"hello attachment"
    assert "SAMPLE_TOKEN_001" in _texts(attached_path)[0]

    extracted = _invoker().invoke(
        "pdf.extract_attachments",
        _params(attached_path, out, filename="out.zip"),
    )
    assert extracted.artifacts[0].media_type == "application/zip"
    assert extracted.payload["attachment_count"] == 2
    with zipfile.ZipFile(extracted.artifacts[0].path) as zf:
        assert set(zf.namelist()) == {"notes.txt", "data.bin"}
        assert zf.read("notes.txt") == b"hello attachment"
        assert zf.read("data.bin") == b"\x00\x01\x02\x03"


def test_add_attachments_keeps_existing_ones(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    first = tmp_path / "first.txt"
    first.write_bytes(b"first")
    second = tmp_path / "second.txt"
    second.write_bytes(b"second")
    one = _invoker().invoke("pdf.add_attachments", _params(sample_pdf, out, files=[str(first)]))
    two = _invoker().invoke(
        "pdf.add_attachments",
        _params(Path(one.artifacts[0].path), out, files=[str(second)], filename="two.pdf"),
    )
    reader = pypdf.PdfReader(str(two.artifacts[0].path))
    assert set(reader.attachments.keys()) == {"first.txt", "second.txt"}
    assert reader.attachments["first.txt"][0] == b"first"
    assert reader.attachments["second.txt"][0] == b"second"


def test_extract_attachments_without_attachments_and_missing_file(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    empty = _invoker().invoke("pdf.extract_attachments", _params(sample_pdf, out))
    assert empty.payload["attachment_count"] == 0
    with zipfile.ZipFile(empty.artifacts[0].path) as zf:
        assert zf.namelist() == []

    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.add_attachments", _params(sample_pdf, out, files=[str(tmp_path / "nope.txt")])
        )
    assert exc.value.code == ErrorCode.INPUT_NOT_FOUND


# ---- M-04 font list -----------------------------------------------------

def test_list_fonts_reports_non_embedded_type1(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke("pdf.list_fonts", _params(sample_pdf, _out(tmp_path)))
    artifact = res.artifacts[0]
    assert artifact.media_type == "application/json"
    report = json.loads(Path(artifact.path).read_text(encoding="utf-8"))
    assert report["page_count"] == 6
    assert report["font_count"] >= 1
    helvetica = [f for f in report["fonts"] if f["base_font"] == "Helvetica"]
    assert helvetica and helvetica[0]["subtype"] == "Type1"
    assert helvetica[0]["embedded"] is False
    assert helvetica[0]["pages"] == [1, 2, 3, 4, 5, 6]
    assert "Helvetica" in report["non_embedded"]
    assert res.payload["font_count"] == report["font_count"]


def test_list_fonts_detects_embedded_font_from_overlay(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    stamped = _invoker().invoke(
        "pdf.add_text",
        _params(sample_pdf, out, text="EMBEDDED CHECK", page=1, x_mm=20, y_mm=20, font_size=18),
    )
    res = _invoker().invoke("pdf.list_fonts", _params(Path(stamped.artifacts[0].path), out))
    report = json.loads(Path(res.artifacts[0].path).read_text(encoding="utf-8"))
    embedded = [f for f in report["fonts"] if f["embedded"]]
    assert embedded, "expected at least one embedded font from the Qt overlay"
    assert all(1 in f["pages"] for f in embedded)
    assert res.payload["non_embedded_count"] == len(report["non_embedded"])
