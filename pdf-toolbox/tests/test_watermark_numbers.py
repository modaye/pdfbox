"""E-04 / S-05 / P-22 / E-03: watermark and page-number overlay tools."""
from __future__ import annotations

from pathlib import Path

import pypdf
import pypdfium2 as pdfium
import pytest
from PySide6.QtGui import QColor, QImage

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


def _dark_pixels(image: QImage, x0: int, y0: int, x1: int, y1: int, threshold: int = 240) -> int:
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(image.width(), x1), min(image.height(), y1)
    count = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            color = image.pixelColor(x, y)
            if (color.red() + color.green() + color.blue()) / 3 < threshold:
                count += 1
    return count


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


def _make_image(path: Path, width: int, height: int, color: str) -> Path:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor(color))
    assert image.save(str(path))
    return path


# ---- E-04 / S-05 watermark ---------------------------------------------

def test_text_watermark_tiled_on_all_pages(sample_pdf: Path, tmp_path: Path):
    before = _render(sample_pdf, 0)
    baseline_dark = _dark_pixels(before, 0, 0, before.width(), before.height())

    res = _invoker().invoke(
        "pdf.watermark",
        _params(
            sample_pdf, _out(tmp_path),
            text="DRAFT COPY", opacity=0.6, rotation=45, font_size=48, color="#000000",
        ),
    )
    assert res.artifacts[0].page_count == 6
    assert res.payload["watermarked_pages"] == [1, 2, 3, 4, 5, 6]
    assert res.payload["kind"] == "text"
    texts = _texts(res.artifacts[0].path)
    for idx, text in enumerate(texts, start=1):
        assert f"SAMPLE_TOKEN_{idx:03d}" in text
        assert "DRAFT COPY" in text
    after = _render(res.artifacts[0].path, 0)
    assert _dark_pixels(after, 0, 0, after.width(), after.height()) > baseline_dark * 5


def test_watermark_odd_and_even_pages(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    odd = _invoker().invoke(
        "pdf.watermark",
        _params(sample_pdf, out, text="ODD_MARK", pages_mode="odd", opacity=0.8),
    )
    assert odd.payload["watermarked_pages"] == [1, 3, 5]
    odd_texts = _texts(odd.artifacts[0].path)
    for idx, text in enumerate(odd_texts, start=1):
        assert ("ODD_MARK" in text) is (idx % 2 == 1)

    even = _invoker().invoke(
        "pdf.watermark",
        _params(sample_pdf, out, text="EVEN_MARK", pages_mode="even", opacity=0.8),
    )
    assert even.payload["watermarked_pages"] == [2, 4, 6]
    even_texts = _texts(even.artifacts[0].path)
    for idx, text in enumerate(even_texts, start=1):
        assert ("EVEN_MARK" in text) is (idx % 2 == 0)


def test_watermark_ranges_and_behind_center_single(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.watermark",
        _params(
            sample_pdf, _out(tmp_path),
            text="CONFIDENTIAL", ranges="2-3", tile=False, behind=True,
            rotation=0, opacity=0.5, color="#000000",
        ),
    )
    assert res.payload["watermarked_pages"] == [2, 3]
    texts = _texts(res.artifacts[0].path)
    assert "CONFIDENTIAL" not in texts[0]
    assert "CONFIDENTIAL" in texts[1]
    assert "CONFIDENTIAL" in texts[2]
    assert "CONFIDENTIAL" not in texts[3]
    # Content still extractable when watermark is placed behind
    assert "SAMPLE_TOKEN_002" in texts[1]
    # Center placement: middle band of page 2 must contain dark pixels
    image = _render(res.artifacts[0].path, 1)
    mid = _dark_pixels(image, 0, image.height() // 3, image.width(), image.height() * 2 // 3)
    assert mid > 0


def test_image_watermark_draws_image(sample_pdf: Path, tmp_path: Path):
    logo = _make_image(tmp_path / "logo.png", 160, 80, "#ff0000")
    res = _invoker().invoke(
        "pdf.watermark",
        _params(
            sample_pdf, _out(tmp_path),
            kind="image", image_path=str(logo), opacity=1.0, rotation=0,
            tile=False, image_scale=0.5,
        ),
    )
    assert res.payload["kind"] == "image"
    assert res.payload["watermarked_pages"] == [1, 2, 3, 4, 5, 6]
    image = _render(res.artifacts[0].path, 0)
    assert _has_color(image, 255, 0, 0)
    # Original text must survive image overlay
    assert "SAMPLE_TOKEN_001" in _texts(res.artifacts[0].path)[0]


def test_watermark_validation_errors(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.watermark", _params(sample_pdf, out, kind="text", text="   "))
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.watermark", _params(sample_pdf, out, kind="image"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    bad = tmp_path / "not_an_image.png"
    bad.write_bytes(b"not really an image")
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.watermark",
            _params(sample_pdf, out, kind="image", image_path=str(bad)),
        )
    assert exc.value.code == ErrorCode.PDF_UNSUPPORTED_FEATURE

    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.watermark",
            _params(sample_pdf, out, text="X", ranges="9-12"),
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-22 / E-03 page numbers ------------------------------------------

def test_page_numbers_bottom_center_all_pages(sample_pdf: Path, tmp_path: Path):
    original = _render(sample_pdf, 0)
    assert _dark_pixels(original, 0, 760, original.width(), original.height()) == 0

    res = _invoker().invoke(
        "pdf.add_page_numbers",
        _params(
            sample_pdf, _out(tmp_path), font_size=12, color="#000000", margin_mm=12,
        ),
    )
    assert res.artifacts[0].page_count == 6
    assert res.payload["numbered_pages"] == [1, 2, 3, 4, 5, 6]
    texts = _texts(res.artifacts[0].path)
    for idx, text in enumerate(texts, start=1):
        assert f"SAMPLE_TOKEN_{idx:03d}" in text
        assert str(idx) in text
    after = _render(res.artifacts[0].path, 0)
    # Bottom strip now has the number, top area stays untouched
    assert _dark_pixels(after, 0, 780, after.width(), after.height()) > 0
    center_x0, center_x1 = after.width() // 2 - 40, after.width() // 2 + 40
    assert _dark_pixels(after, center_x0, 780, center_x1, after.height()) > 0
    assert _dark_pixels(after, 0, 780, after.width() // 3, after.height()) == 0


def test_page_numbers_format_skip_first_and_start_at(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.add_page_numbers",
        _params(
            sample_pdf, _out(tmp_path),
            format="Page {page} of {total}", skip_first=True, start_at=1,
            font_size=12, color="#000000",
        ),
    )
    assert res.payload["numbered_pages"] == [2, 3, 4, 5, 6]
    texts = _texts(res.artifacts[0].path)
    assert "Page" not in texts[0]
    assert texts[0].strip() == "SAMPLE_TOKEN_001"
    assert "Page 1 of 6" in texts[1]
    assert "Page 5 of 6" in texts[5]


def test_page_numbers_ranges_start_at_and_top_right(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.add_page_numbers",
        _params(
            sample_pdf, _out(tmp_path),
            position="top-right", ranges="2-3", start_at=5,
            font_size=12, color="#000000", margin_mm=10,
        ),
    )
    assert res.payload["numbered_pages"] == [2, 3]
    texts = _texts(res.artifacts[0].path)
    assert "5" not in texts[0]
    assert "5" in texts[1]
    assert "6" in texts[2]
    image = _render(res.artifacts[0].path, 1)
    assert _dark_pixels(image, image.width() * 2 // 3, 0, image.width(), 60) > 0
    assert _dark_pixels(image, 0, 780, image.width(), image.height()) == 0
    # Page 1 not selected -> no page number drawn anywhere
    page1 = _render(res.artifacts[0].path, 0)
    assert _dark_pixels(page1, 0, 780, page1.width(), page1.height()) == 0


def test_page_numbers_chinese_format_renders(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.add_page_numbers",
        _params(
            sample_pdf, _out(tmp_path),
            format="第 {page} / {total} 页", font_size=12, color="#000000",
        ),
    )
    assert res.payload["numbered_pages"] == [1, 2, 3, 4, 5, 6]
    image = _render(res.artifacts[0].path, 0)
    assert _dark_pixels(image, 0, 780, image.width(), image.height()) > 0


def test_page_numbers_validation_errors(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.add_page_numbers", _params(sample_pdf, out, format="{foo}"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.add_page_numbers", _params(sample_pdf, out, format="{page"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.add_page_numbers", _params(sample_pdf, out, ranges="8-9"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
