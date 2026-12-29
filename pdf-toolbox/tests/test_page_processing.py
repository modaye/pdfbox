"""P-20 / P-23 / P-25 / P-31 / S-19: booklet, bates, blank pages, filter pages, sensitive scan."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pypdf
import pypdfium2 as pdfium
import pytest

from corpus.generate import make_pdf
from pdf_toolbox.application.invoker import ToolInvoker
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.tools import build_registry

TOKEN_RE = re.compile(r"SAMPLE_TOKEN_\d{3}")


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


def _tokens(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text))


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


def _dark_pixels(path: str | Path, page_index: int, region: tuple[int, int, int, int]) -> int:
    doc = pdfium.PdfDocument(str(path))
    try:
        page = doc[page_index]
        bitmap = page.render(scale=1.0)
        width, height = bitmap.width, bitmap.height
        buf = bytes(bitmap.buffer)
        page.close()
    finally:
        doc.close()
    x0, y0, x1, y1 = region
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(width, x1), min(height, y1)
    count = 0
    for y in range(y0, y1):
        row = y * bitmap.stride
        for x in range(x0, x1):
            b = buf[row + x * 3]
            g = buf[row + x * 3 + 1]
            r = buf[row + x * 3 + 2]
            if (r + g + b) / 3 < 220:
                count += 1
    return count


# ---- P-20 booklet -------------------------------------------------------

def test_booklet_six_pages_pads_to_eight(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke("pdf.booklet", _params(sample_pdf, _out(tmp_path)))
    assert res.artifacts[0].page_count == 4
    assert res.payload["sheets"] == 2
    assert res.payload["output_pages"] == 4
    assert res.payload["padded_pages"] == 8
    texts = _texts(res.artifacts[0].path)
    assert _tokens(texts[0]) == {"SAMPLE_TOKEN_001"}
    assert _tokens(texts[1]) == {"SAMPLE_TOKEN_002"}
    assert _tokens(texts[2]) == {"SAMPLE_TOKEN_006", "SAMPLE_TOKEN_003"}
    assert _tokens(texts[3]) == {"SAMPLE_TOKEN_004", "SAMPLE_TOKEN_005"}
    for w, h in _sizes(res.artifacts[0].path):
        assert abs(w - 841.9) < 1.0 and abs(h - 595.3) < 1.0


def test_booklet_exact_multiple_of_four(tmp_path: Path):
    pdf = make_pdf(tmp_path / "four.pdf", ["SAMPLE_TOKEN_001", "SAMPLE_TOKEN_002",
                                           "SAMPLE_TOKEN_003", "SAMPLE_TOKEN_004"])
    res = _invoker().invoke(
        "pdf.booklet",
        _params(pdf, _out(tmp_path), pad_blank=False, paper="a4", orientation="portrait",
                margin_mm=10, gap_mm=5, filename="booklet.pdf"),
    )
    assert res.artifacts[0].page_count == 2
    assert res.payload["sheets"] == 1
    texts = _texts(res.artifacts[0].path)
    assert _tokens(texts[0]) == {"SAMPLE_TOKEN_004", "SAMPLE_TOKEN_001"}
    assert _tokens(texts[1]) == {"SAMPLE_TOKEN_002", "SAMPLE_TOKEN_003"}
    assert _sizes(res.artifacts[0].path)[0] == (595.3, 841.9)


def test_booklet_rejects_non_multiple_without_padding_and_tiny_cells(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.booklet", _params(sample_pdf, out, pad_blank=False))
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.booklet",
            _params(sample_pdf, out, paper="a5", orientation="portrait", margin_mm=50, gap_mm=50),
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-23 bates ---------------------------------------------------------

def test_bates_numbering_all_pages(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.bates",
        _params(
            sample_pdf, _out(tmp_path),
            prefix="ABC-", suffix="-X", start=100, digits=6,
            position="bottom-right", font_size=12, color="#000000",
        ),
    )
    assert res.artifacts[0].page_count == 6
    assert res.payload["numbered_pages"] == [1, 2, 3, 4, 5, 6]
    assert res.payload["start"] == 100 and res.payload["digits"] == 6
    texts = _texts(res.artifacts[0].path)
    for idx, text in enumerate(texts, start=1):
        assert f"SAMPLE_TOKEN_{idx:03d}" in text
        assert f"ABC-{100 + idx - 1:06d}-X" in text
    assert _dark_pixels(res.artifacts[0].path, 0, (420, 790, 595, 842)) > 10


def test_bates_ranges_start_and_digits(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.bates",
        _params(sample_pdf, _out(tmp_path), prefix="B", start=5, digits=3, ranges="2-3",
                position="top-left", font_size=10),
    )
    assert res.payload["numbered_pages"] == [2, 3]
    texts = _texts(res.artifacts[0].path)
    assert "B005" not in texts[0]
    assert "B005" in texts[1]
    assert "B006" in texts[2]
    assert _dark_pixels(res.artifacts[0].path, 1, (0, 0, 200, 80)) > 5


def test_bates_validation(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.bates", _params(sample_pdf, out, digits=0))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.bates", _params(sample_pdf, out, start=-1))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.bates", _params(sample_pdf, out, ranges="9-10"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-25 remove blank pages -------------------------------------------

def _blank_mixed_pdf(tmp_path: Path) -> Path:
    return make_pdf(tmp_path / "mixed.pdf", ["ALPHA", "", "BETA", "", "GAMMA", ""])


def test_remove_blank_pages_detects_and_deletes(tmp_path: Path):
    pdf = _blank_mixed_pdf(tmp_path)
    res = _invoker().invoke("pdf.remove_blank_pages", _params(pdf, _out(tmp_path)))
    assert res.payload["blank_pages"] == [2, 4, 6]
    assert res.payload["kept_pages"] == [1, 3, 5]
    assert res.payload["dry_run"] is False
    assert res.artifacts[0].page_count == 3
    assert _texts(res.artifacts[0].path) == ["ALPHA", "BETA", "GAMMA"]


def test_remove_blank_pages_dry_run_keeps_all(tmp_path: Path):
    pdf = _blank_mixed_pdf(tmp_path)
    res = _invoker().invoke(
        "pdf.remove_blank_pages", _params(pdf, _out(tmp_path), dry_run=True)
    )
    assert res.payload["blank_pages"] == [2, 4, 6]
    assert res.payload["kept_pages"] == [1, 2, 3, 4, 5, 6]
    assert res.payload["dry_run"] is True
    assert res.artifacts[0].page_count == 6


def test_remove_blank_pages_all_blank_rejected(tmp_path: Path):
    pdf = make_pdf(tmp_path / "all_blank.pdf", ["", "  "])
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.remove_blank_pages", _params(pdf, _out(tmp_path)))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


def test_remove_blank_pages_keeps_pages_with_text(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke("pdf.remove_blank_pages", _params(sample_pdf, _out(tmp_path)))
    assert res.payload["blank_pages"] == []
    assert res.artifacts[0].page_count == 6


# ---- P-31 filter pages --------------------------------------------------

def test_filter_pages_keep_with_regex(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.filter_pages",
        _params(sample_pdf, _out(tmp_path), keyword="TOKEN_00[35]", regex=True, mode="keep"),
    )
    assert res.payload["matched_pages"] == [3, 5]
    assert res.payload["kept_pages"] == [3, 5]
    assert res.artifacts[0].page_count == 2
    assert _texts(res.artifacts[0].path) == ["SAMPLE_TOKEN_003", "SAMPLE_TOKEN_005"]


def test_filter_pages_remove_and_ranges(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    removed = _invoker().invoke(
        "pdf.filter_pages",
        _params(sample_pdf, out, keyword="TOKEN_001", mode="remove", filename="removed.pdf"),
    )
    assert removed.payload["matched_pages"] == [1]
    assert removed.payload["kept_pages"] == [2, 3, 4, 5, 6]
    assert _texts(removed.artifacts[0].path)[0] == "SAMPLE_TOKEN_002"

    ranged = _invoker().invoke(
        "pdf.filter_pages",
        _params(sample_pdf, out, keyword="TOKEN", mode="keep", ranges="1-3", filename="ranged.pdf"),
    )
    assert ranged.payload["matched_pages"] == [1, 2, 3]
    assert ranged.artifacts[0].page_count == 3


def test_filter_pages_case_sensitivity_and_validation(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    insensitive = _invoker().invoke(
        "pdf.filter_pages", _params(sample_pdf, out, keyword="sample_token_002")
    )
    assert insensitive.payload["matched_pages"] == [2]

    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.filter_pages", _params(sample_pdf, out, keyword="sample_token_002", case_sensitive=True)
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS

    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.filter_pages", _params(sample_pdf, out, keyword="[", regex=True))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- S-19 sensitive scan ------------------------------------------------

def test_scan_sensitive_reports_pages_metadata_and_context(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.scan_sensitive",
        _params(
            sample_pdf, _out(tmp_path),
            keywords=["TOKEN_003", "synthetic"],
            regex=r"TOKEN_00[12]",
        ),
    )
    artifact = res.artifacts[0]
    assert artifact.media_type == "application/json"
    assert Path(artifact.path).name.endswith("_sensitive_scan.json")
    report = json.loads(Path(artifact.path).read_text(encoding="utf-8"))
    assert report["page_count"] == 6
    assert report["matched_pages"] == [1, 2, 3]
    assert report["total_matches"] == len(report["matches"]) >= 4
    page_hits = [m for m in report["matches"] if m["page"] is not None]
    assert {m["page"] for m in page_hits} == {1, 2, 3}
    metadata_hits = [m for m in report["matches"] if m["kind"] == "metadata"]
    assert any(m["field"] == "/Title" and m["value"].lower() == "synthetic" for m in metadata_hits)
    sample = next(m for m in page_hits if m["page"] == 1)
    assert "TOKEN_001" in sample["context"]
    assert res.payload["total_matches"] == report["total_matches"]


def test_scan_sensitive_no_metadata_and_empty_result(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.scan_sensitive",
        _params(
            sample_pdf, _out(tmp_path),
            keywords=["token_003"], case_sensitive=True, include_metadata=False,
            filename="none.json",
        ),
    )
    report = json.loads(Path(res.artifacts[0].path).read_text(encoding="utf-8"))
    assert report["total_matches"] == 0
    assert report["matched_pages"] == []
    assert report["matches"] == []


def test_scan_sensitive_validation(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.scan_sensitive", _params(sample_pdf, out))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.scan_sensitive", _params(sample_pdf, out, regex="("))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
