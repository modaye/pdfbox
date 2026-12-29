"""E-01 / E-02 / Z-01: add text, add image and lossy compression tools."""
from __future__ import annotations

import unicodedata
import unicodedata
from pathlib import Path

import pypdf
import pypdfium2 as pdfium
import pytest
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter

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
    # Qt/Windows CJK glyphs may map to Kangxi-radical codepoints on extraction; NFKC folds them back.
    return [unicodedata.normalize("NFKC", " ".join((p.extract_text() or "").split())) for p in reader.pages]


def _render(path: str | Path, page_index: int = 0, scale: float = 1.0) -> QImage:
    doc = pdfium.PdfDocument(str(path))
    try:
        page = doc[page_index]
        bitmap = page.render(scale=scale)
        image = QImage(
            bytes(bitmap.buffer),
            bitmap.width,
            bitmap.height,
            bitmap.stride,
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


def _count_pixels(image: QImage, region: tuple[int, int, int, int], predicate) -> int:
    x0, y0, x1, y1 = region
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(image.width(), x1), min(image.height(), y1)
    count = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            if predicate(image.pixelColor(x, y)):
                count += 1
    return count


def _dark(color: QColor) -> bool:
    return (color.red() + color.green() + color.blue()) / 3 < 200


def _is_red(color: QColor) -> bool:
    return color.red() > 150 and color.red() - max(color.green(), color.blue()) > 60


def _is_blue(color: QColor) -> bool:
    return color.blue() > 150 and color.blue() - max(color.red(), color.green()) > 40


def _is_green(color: QColor) -> bool:
    return color.green() > 150 and color.green() - max(color.red(), color.blue()) > 60


def _bbox(image: QImage, predicate) -> tuple[int, int, int, int] | None:
    min_x, min_y, max_x, max_y = image.width(), image.height(), -1, -1
    for y in range(image.height()):
        for x in range(image.width()):
            if predicate(image.pixelColor(x, y)):
                min_x, min_y = min(min_x, x), min(min_y, y)
                max_x, max_y = max(max_x, x), max(max_y, y)
    if max_x < 0:
        return None
    return min_x, min_y, max_x, max_y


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


# ---- E-01 add text ------------------------------------------------------

def test_add_text_single_page_top_left(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.add_text",
        _params(
            sample_pdf, _out(tmp_path),
            text="HELLO NOTE", page=1, x_mm=20, y_mm=20, font_size=24, color="#000000",
        ),
    )
    assert res.artifacts[0].page_count == 6
    assert res.payload["text_pages"] == [1]
    texts = _texts(res.artifacts[0].path)
    assert "HELLO NOTE" in texts[0]
    assert "SAMPLE_TOKEN_001" in texts[0]
    assert "HELLO NOTE" not in texts[1]
    image = _render(res.artifacts[0].path, 0)
    # 20mm from top -> text sits in the top-left band above the original token line
    assert _count_pixels(image, (40, 0, 300, 100), _dark) > 30
    assert _count_pixels(_render(sample_pdf, 0), (40, 0, 300, 100), _dark) == 0


def test_add_text_all_pages_chinese_wrap_center_color(sample_pdf: Path, tmp_path: Path):
    text = "这是一段较长的中文说明文字，用于验证自动换行与居中对齐"
    res = _invoker().invoke(
        "pdf.add_text",
        _params(
            sample_pdf, _out(tmp_path),
            text=text, all_pages=True, x_mm=20, y_mm=40, box_width_mm=60,
            font_size=14, align="center", color="#cc0000", bold=True,
        ),
    )
    assert res.payload["text_pages"] == [1, 2, 3, 4, 5, 6]
    texts = _texts(res.artifacts[0].path)
    for idx, page_text in enumerate(texts, start=1):
        assert f"SAMPLE_TOKEN_{idx:03d}" in page_text
        assert "自动换行" in page_text
    image = _render(res.artifacts[0].path, 0)
    # Wrapped text spans several lines below y=40mm (~113pt)
    assert _count_pixels(image, (50, 120, 290, 400), _is_red) > 100


def test_add_text_rotation_opacity_and_validation(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    res = _invoker().invoke(
        "pdf.add_text",
        _params(
            sample_pdf, out,
            text="ROTATED", page=2, x_mm=60, y_mm=80, font_size=20,
            rotation=30, opacity=0.5,
        ),
    )
    assert res.payload["text_pages"] == [2]
    assert "ROTATED" in _texts(res.artifacts[0].path)[1]

    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.add_text", _params(sample_pdf, out, text="   "))
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.add_text", _params(sample_pdf, out, text="X", page=9))
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.add_text",
            _params(sample_pdf, out, text="WIDE", x_mm=150, box_width_mm=100),
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.add_text",
            _params(sample_pdf, out, text="OFF", x_mm=209.5, y_mm=20),
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- E-02 add image -----------------------------------------------------

def test_add_image_position_and_width(sample_pdf: Path, tmp_path: Path):
    logo = _make_image(tmp_path / "logo.png", 200, 100, "#ff0000")
    res = _invoker().invoke(
        "pdf.add_image",
        _params(
            sample_pdf, _out(tmp_path),
            image_path=str(logo), page=1, x_mm=20, y_mm=20, width_mm=60,
        ),
    )
    assert res.artifacts[0].page_count == 6
    assert res.payload["image_pages"] == [1]
    assert "SAMPLE_TOKEN_001" in _texts(res.artifacts[0].path)[0]
    image = _render(res.artifacts[0].path, 0)
    # 60mm wide -> ~170pt wide, 2:1 aspect -> ~85pt tall, at (56.7, 56.7)
    bbox = _bbox(image, _is_red)
    assert bbox is not None
    min_x, min_y, max_x, max_y = bbox
    assert abs((max_x - min_x) - 170) <= 4
    assert abs((max_y - min_y) - 85) <= 4
    assert abs(min_x - 57) <= 3 and abs(min_y - 57) <= 3
    # Other pages untouched
    assert _bbox(_render(res.artifacts[0].path, 1), _is_red) is None


def test_add_image_all_pages_opacity_and_rotation(sample_pdf: Path, tmp_path: Path):
    stamp = _make_image(tmp_path / "stamp.png", 120, 120, "#0000ff")
    res = _invoker().invoke(
        "pdf.add_image",
        _params(
            sample_pdf, _out(tmp_path),
            image_path=str(stamp), all_pages=True, x_mm=80, y_mm=120,
            width_mm=40, opacity=0.5, rotation=45,
        ),
    )
    assert res.payload["image_pages"] == [1, 2, 3, 4, 5, 6]
    for page_index in (0, 5):
        image = _render(res.artifacts[0].path, page_index)
        assert _count_pixels(image, (150, 280, 450, 560), _is_blue) > 500


def test_add_image_keep_aspect_vs_stretch(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    square = _make_image(tmp_path / "square.png", 100, 100, "#00cc00")
    contained = _invoker().invoke(
        "pdf.add_image",
        _params(
            sample_pdf, out, image_path=str(square), x_mm=20, y_mm=20,
            width_mm=80, height_mm=40, keep_aspect=True,
        ),
    )
    bbox = _bbox(_render(contained.artifacts[0].path, 0), _is_green)
    assert bbox is not None
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    assert abs(w - h) <= 3 and abs(w - 113) <= 4  # 40mm box side

    stretched = _invoker().invoke(
        "pdf.add_image",
        _params(
            sample_pdf, out, image_path=str(square), x_mm=20, y_mm=20,
            width_mm=80, height_mm=40, keep_aspect=False,
        ),
    )
    bbox2 = _bbox(_render(stretched.artifacts[0].path, 0), _is_green)
    assert bbox2 is not None
    w2 = bbox2[2] - bbox2[0]
    h2 = bbox2[3] - bbox2[1]
    assert abs(w2 - 227) <= 4 and abs(h2 - 113) <= 4


def test_add_image_auto_fit_shrinks_oversized_image(sample_pdf: Path, tmp_path: Path):
    huge = _make_image(tmp_path / "huge.png", 1600, 800, "#00cc00")
    res = _invoker().invoke(
        "pdf.add_image",
        _params(sample_pdf, _out(tmp_path), image_path=str(huge), x_mm=20, y_mm=20),
    )
    image = _render(res.artifacts[0].path, 0)
    bbox = _bbox(image, _is_green)
    assert bbox is not None
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    assert w <= 595 - 56 and h <= 842 - 56
    assert abs(w / h - 2.0) < 0.05


def test_add_image_errors(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.add_image", _params(sample_pdf, out, image_path=str(tmp_path / "missing.png"))
        )
    assert exc.value.code == ErrorCode.INPUT_NOT_FOUND

    bad = tmp_path / "bad.png"
    bad.write_bytes(b"not an image")
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.add_image", _params(sample_pdf, out, image_path=str(bad)))
    assert exc.value.code == ErrorCode.PDF_UNSUPPORTED_FEATURE

    square = _make_image(tmp_path / "sq.png", 50, 50, "#00cc00")
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.add_image",
            _params(sample_pdf, out, image_path=str(square), x_mm=180, width_mm=100),
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.add_image", _params(sample_pdf, out, image_path=str(square), page=9)
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- Z-01 lossy compression --------------------------------------------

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
    return res.artifacts[0].path


def test_compress_lossy_reduces_size_and_keeps_pages(tmp_path: Path):
    heavy = _image_heavy_pdf(tmp_path, pages=3)
    before = Path(heavy).stat().st_size
    out = _out(tmp_path)
    res = _invoker().invoke(
        "pdf.compress_lossy",
        {
            "source": {"path": str(heavy)},
            "dpi": 72,
            "quality": 55,
            "output": {"directory": str(out), "conflict": "auto_rename"},
        },
    )
    after = Path(res.artifacts[0].path).stat().st_size
    assert res.artifacts[0].page_count == 3
    assert res.payload["pages"] == 3
    assert res.payload["dpi"] == 72
    assert after < before
    assert res.payload["output_bytes"] == after
    sizes = _sizes(res.artifacts[0].path)
    for w, h in sizes:
        assert abs(w - 595.3) < 1.5 and abs(h - 841.9) < 1.5
    # Rendered output is not blank
    image = _render(res.artifacts[0].path, 0)
    assert _count_pixels(image, (0, 0, image.width(), image.height()), lambda c: not _is_white(c)) > 1000


def _is_white(color: QColor) -> bool:
    return color.red() > 240 and color.green() > 240 and color.blue() > 240


def test_compress_lossy_higher_dpi_is_larger(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    low = _invoker().invoke(
        "pdf.compress_lossy",
        _params(sample_pdf, out, dpi=72, quality=70, filename="low.pdf"),
    )
    high = _invoker().invoke(
        "pdf.compress_lossy",
        _params(sample_pdf, out, dpi=300, quality=70, filename="high.pdf"),
    )
    assert Path(low.artifacts[0].path).stat().st_size < Path(high.artifacts[0].path).stat().st_size
    assert low.artifacts[0].page_count == 6
    assert _sizes(low.artifacts[0].path)[0] == (595.0, 842.0)
    # Rasterized output no longer carries selectable text
    assert all(token not in " ".join(_texts(low.artifacts[0].path)) for token in ("SAMPLE_TOKEN",))


def test_compress_lossy_grayscale_output(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.compress_lossy",
        _params(sample_pdf, _out(tmp_path), dpi=72, quality=70, grayscale=True),
    )
    assert res.payload["grayscale"] is True
    image = _render(res.artifacts[0].path, 0)
    gray_pixels = 0
    for y in range(0, image.height(), 7):
        for x in range(0, image.width(), 7):
            color = image.pixelColor(x, y)
            if abs(color.red() - color.green()) <= 2 and abs(color.green() - color.blue()) <= 2:
                gray_pixels += 1
    total = len(range(0, image.height(), 7)) * len(range(0, image.width(), 7))
    assert gray_pixels == total


def test_compress_lossy_rejects_out_of_range_dpi(sample_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.compress_lossy", _params(sample_pdf, _out(tmp_path), dpi=10))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
