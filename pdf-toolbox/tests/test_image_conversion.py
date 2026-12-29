"""C-08 / I-04: PDF <-> images conversion tools."""
from __future__ import annotations

from pathlib import Path

import pypdfium2 as pdfium
import pytest
from PySide6.QtGui import QColor, QImage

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


def _make_image(path: Path, width: int, height: int, color: str) -> Path:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor(color))
    assert image.save(str(path))
    return path


def _pdf_sizes(path: str | Path) -> list[tuple[float, float]]:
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


def _render_pdf_page(path: str | Path, page_index: int = 0, scale: float = 1.0) -> QImage:
    doc = pdfium.PdfDocument(str(path))
    page = doc[page_index]
    bitmap = page.render(scale=scale)
    data = bytes(bitmap.buffer)
    image = QImage(data, bitmap.width, bitmap.height, bitmap.stride, QImage.Format.Format_BGR888).copy()
    page.close()
    doc.close()
    return image


def _has_color(image: QImage, red: int, green: int, blue: int, tolerance: int = 45) -> bool:
    step = max(1, min(image.width(), image.height()) // 40)
    for y in range(0, image.height(), step):
        for x in range(0, image.width(), step):
            color = image.pixelColor(x, y)
            if (
                abs(color.red() - red) <= tolerance
                and abs(color.green() - green) <= tolerance
                and abs(color.blue() - blue) <= tolerance
            ):
                return True
    return False


# ---- C-08 PDF -> images -------------------------------------------------

def test_to_images_png_all_pages_at_72dpi(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.to_images",
        {
            "source": {"path": str(sample_pdf)},
            "format": "png",
            "dpi": 72,
            "output": {"directory": str(_out(tmp_path)), "conflict": "fail"},
        },
    )
    assert len(res.artifacts) == 6
    assert [Path(a.path).name for a in res.artifacts] == [f"sample_p{i:03d}.png" for i in range(1, 7)]
    assert all(a.media_type == "image/png" for a in res.artifacts)
    first = QImage(res.artifacts[0].path)
    assert (first.width(), first.height()) == (595, 842)
    assert res.engine_report.verification["sample_p001.png"]["verifier"] == "file_bytes"
    assert res.payload["image_count"] == 6


def test_to_images_dpi_scales_output(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.to_images",
        {
            "source": {"path": str(sample_pdf)},
            "format": "png",
            "dpi": 144,
            "ranges": "1",
            "output": {"directory": str(_out(tmp_path)), "conflict": "fail"},
        },
    )
    assert len(res.artifacts) == 1
    image = QImage(res.artifacts[0].path)
    assert (image.width(), image.height()) == (1190, 1684)


def test_to_images_jpg_and_webp_with_ranges(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    jpg = _invoker().invoke(
        "pdf.to_images",
        {
            "source": {"path": str(sample_pdf)},
            "format": "jpg",
            "quality": 80,
            "ranges": "1,3",
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    assert [Path(a.path).name for a in jpg.artifacts] == ["sample_p001.jpg", "sample_p003.jpg"]
    assert all(a.media_type == "image/jpeg" for a in jpg.artifacts)
    assert not QImage(jpg.artifacts[0].path).isNull()

    webp = _invoker().invoke(
        "pdf.to_images",
        {
            "source": {"path": str(sample_pdf)},
            "format": "webp",
            "ranges": "2",
            "filename_prefix": "cover",
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    assert Path(webp.artifacts[0].path).name == "cover_p002.webp"
    assert webp.artifacts[0].media_type == "image/webp"
    assert not QImage(webp.artifacts[0].path).isNull()


def test_to_images_rejects_invalid_dpi(sample_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.to_images",
            {
                "source": {"path": str(sample_pdf)},
                "dpi": 10,
                "output": {"directory": str(_out(tmp_path)), "conflict": "fail"},
            },
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- I-04 images -> PDF -------------------------------------------------

def test_from_images_creates_multipage_pdf_with_colors(tmp_path: Path):
    red = _make_image(tmp_path / "red.png", 200, 100, "#ff0000")
    blue = _make_image(tmp_path / "blue.png", 100, 200, "#0000ff")
    res = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(red), str(blue)],
            "page_size": "a4",
            "margin_mm": 10,
            "output": {"directory": str(_out(tmp_path)), "conflict": "fail"},
            "filename": "photos.pdf",
        },
    )
    artifact = res.artifacts[0]
    assert artifact.media_type == "application/pdf"
    assert artifact.page_count == 2
    assert Path(artifact.path).name == "photos.pdf"
    assert _pdf_sizes(artifact.path) == [(595.0, 842.0), (595.0, 842.0)]
    page0 = _render_pdf_page(artifact.path, 0, 0.5)
    page1 = _render_pdf_page(artifact.path, 1, 0.5)
    assert _has_color(page0, 255, 0, 0)
    assert not _has_color(page0, 0, 0, 255)
    assert _has_color(page1, 0, 0, 255)


def test_from_images_auto_page_size_uses_image_aspect(tmp_path: Path):
    wide = _make_image(tmp_path / "wide.png", 200, 100, "#00aa00")
    res = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(wide)],
            "page_size": "auto",
            "margin_mm": 0,
            "output": {"directory": str(_out(tmp_path)), "conflict": "fail"},
        },
    )
    w, h = _pdf_sizes(res.artifacts[0].path)[0]
    # 200 px at 96 dpi = 52.9 mm = 150 pt; 100 px = 75 pt
    assert abs(w - 150.0) < 1.5 and abs(h - 75.0) < 1.5


def test_from_images_landscape_and_cover_fills_page(tmp_path: Path):
    small = _make_image(tmp_path / "small.png", 200, 100, "#ff0000")
    out = _out(tmp_path)
    landscape = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(small)],
            "page_size": "a4",
            "orientation": "landscape",
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    w, h = _pdf_sizes(landscape.artifacts[0].path)[0]
    assert abs(w - 841.9) < 1.0 and abs(h - 595.3) < 1.0

    cover = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(small)],
            "page_size": "a4",
            "margin_mm": 0,
            "fit": "cover",
            "output": {"directory": str(out), "conflict": "auto_rename"},
        },
    )
    rendered = _render_pdf_page(cover.artifacts[0].path, 0, 0.25)
    # cover crops and fills the whole sheet: corners must be image colour, not background
    for x, y in ((2, 2), (rendered.width() - 3, 2), (2, rendered.height() - 3)):
        color = rendered.pixelColor(x, y)
        assert color.red() > 200 and color.green() < 60 and color.blue() < 60


def test_from_images_missing_or_invalid_inputs(tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.from_images",
            {
                "images": [str(tmp_path / "missing.png")],
                "output": {"directory": str(_out(tmp_path)), "conflict": "fail"},
            },
        )
    assert exc.value.code == ErrorCode.INPUT_NOT_FOUND

    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not an image")
    with pytest.raises(ToolError) as exc2:
        _invoker().invoke(
            "pdf.from_images",
            {
                "images": [str(broken)],
                "output": {"directory": str(_out(tmp_path)), "conflict": "fail"},
            },
        )
    assert exc2.value.code == ErrorCode.PDF_UNSUPPORTED_FEATURE


def test_images_round_trip_pdf_to_png_to_pdf(tmp_path: Path):
    source = make_pdf(tmp_path / "round.pdf", ["ROUND_TRIP"])
    out = _out(tmp_path)
    images = _invoker().invoke(
        "pdf.to_images",
        {
            "source": {"path": str(source)},
            "format": "png",
            "dpi": 72,
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    rebuilt = _invoker().invoke(
        "pdf.from_images",
        {
            "images": [str(a.path) for a in images.artifacts],
            "page_size": "auto",
            "margin_mm": 0,
            "output": {"directory": str(out), "conflict": "auto_rename"},
            "filename": "rebuilt.pdf",
        },
    )
    w, h = _pdf_sizes(rebuilt.artifacts[0].path)[0]
    assert rebuilt.artifacts[0].page_count == 1
    # auto page size treats rendered pixels as 96 dpi: 595 px -> 157.4 mm -> 446.3 pt
    assert abs(w - 446.3) < 2.0 and abs(h - 631.5) < 2.0
