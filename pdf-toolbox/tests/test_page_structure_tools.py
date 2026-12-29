"""P-06 / P-08 / P-12..P-19 / M-02: page layout, split, interleave and metadata tools."""
from __future__ import annotations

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


def _invoker() -> ToolInvoker:
    return ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))


def _texts(path: str | Path) -> list[str]:
    reader = pypdf.PdfReader(str(path))
    return [(p.extract_text() or "").strip() for p in reader.pages]


def _sizes(path: str | Path) -> list[tuple[float, float]]:
    doc = pdfium.PdfDocument(str(path))
    try:
        result = []
        for i in range(len(doc)):
            page = doc[i]
            result.append((round(page.get_width(), 1), round(page.get_height(), 1)))
            page.close()
        return result
    finally:
        doc.close()


def _params(sample_pdf: Path, out_dir: Path, **extra):
    return {
        "source": {"path": str(sample_pdf)},
        "output": {"directory": str(out_dir), "conflict": "auto_rename"},
        **extra,
    }


def _out(tmp_path: Path) -> Path:
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    return out


# ---- P-06 reorder -------------------------------------------------------

def test_reorder_pages_with_duplicates_and_ranges(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke("pdf.reorder", _params(sample_pdf, _out(tmp_path), order="3,1-2,1"))
    assert res.artifacts[0].page_count == 4
    assert _texts(res.artifacts[0].path) == [
        "SAMPLE_TOKEN_003", "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_002", "SAMPLE_TOKEN_001"
    ]
    assert res.payload["order"] == [3, 1, 2, 1]


def test_reorder_rejects_out_of_bounds_and_malformed(sample_pdf: Path, tmp_path: Path):
    for spec in ("1,9", "0", "3-1", "1,,2", "a"):
        with pytest.raises(ToolError) as exc:
            _invoker().invoke("pdf.reorder", _params(sample_pdf, tmp_path, order=spec))
        assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-08 crop ----------------------------------------------------------

def test_crop_all_pages_uses_cropbox(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.crop",
        _params(sample_pdf, _out(tmp_path), margin_top_mm=10, margin_bottom_mm=10,
                margin_left_mm=10, margin_right_mm=10),
    )
    assert res.artifacts[0].page_count == 6
    reader = pypdf.PdfReader(res.artifacts[0].path)
    box = reader.pages[0].cropbox
    # 10 mm = 28.35 pt on each side of a 595 x 842 pt page
    assert round(float(box.left), 1) == 28.3
    assert round(float(box.bottom), 1) == 28.3
    assert round(float(box.right), 1) == 566.7
    assert round(float(box.top), 1) == 813.7
    w, h = _sizes(res.artifacts[0].path)[0]
    assert abs(w - 538.3) < 1.0 and abs(h - 785.3) < 1.0
    assert _texts(res.artifacts[0].path)[0] == "SAMPLE_TOKEN_001"


def test_crop_selected_pages_only(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.crop",
        _params(sample_pdf, _out(tmp_path), margin_top_mm=20, margin_bottom_mm=0,
                margin_left_mm=0, margin_right_mm=0, ranges="2"),
    )
    reader = pypdf.PdfReader(res.artifacts[0].path)
    assert float(reader.pages[0].cropbox.top) == 842.0
    assert round(float(reader.pages[1].cropbox.top), 1) == round(842.0 - 20 * 72 / 25.4, 1)
    assert float(reader.pages[2].cropbox.top) == 842.0
    assert res.payload["cropped_pages"] == [2]


def test_crop_margins_exceeding_page_rejected(sample_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.crop",
            _params(sample_pdf, tmp_path, margin_top_mm=200, margin_bottom_mm=200,
                    margin_left_mm=0, margin_right_mm=0),
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-18 resize --------------------------------------------------------

def test_resize_to_a5_contain_scales_and_centers(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke("pdf.resize", _params(sample_pdf, _out(tmp_path), paper="a5"))
    assert res.artifacts[0].page_count == 6
    w, h = _sizes(res.artifacts[0].path)[0]
    assert abs(w - 419.5) < 1.0 and abs(h - 595.3) < 1.0
    assert _texts(res.artifacts[0].path)[0] == "SAMPLE_TOKEN_001"
    # The 18pt token must be scaled by min(419.5/595, 595.3/842) ~= 0.705
    doc = pdfium.PdfDocument(res.artifacts[0].path)
    page = doc[0]
    textpage = page.get_textpage()
    box = textpage.get_charbox(0)
    glyph_height = box[3] - box[1]
    assert 6.0 < glyph_height < 11.0
    page.close()
    doc.close()


def test_resize_landscape_stretch_and_custom_paper(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    res = _invoker().invoke(
        "pdf.resize",
        _params(sample_pdf, out, paper="a4", orientation="landscape", fit="stretch", ranges="1"),
    )
    sizes = _sizes(res.artifacts[0].path)
    assert abs(sizes[0][0] - 841.9) < 1.0 and abs(sizes[0][1] - 595.3) < 1.0
    assert abs(sizes[1][0] - 595.0) < 1.0 and abs(sizes[1][1] - 842.0) < 1.0
    assert res.payload["resized_pages"] == 1

    res2 = _invoker().invoke(
        "pdf.resize",
        _params(sample_pdf, out, paper="custom", custom_width_mm=100, custom_height_mm=100),
    )
    w, h = _sizes(res2.artifacts[0].path)[0]
    assert abs(w - 283.5) < 1.0 and abs(h - 283.5) < 1.0


def test_resize_custom_requires_dimensions(sample_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.resize", _params(sample_pdf, tmp_path, paper="custom"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-19 n-up ----------------------------------------------------------

def test_nup_4up_places_four_pages_per_sheet(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke("pdf.nup", _params(sample_pdf, _out(tmp_path), pages_per_sheet=4))
    assert res.artifacts[0].page_count == 2
    assert res.payload["sheets"] == 2
    texts = _texts(res.artifacts[0].path)
    for token in ("SAMPLE_TOKEN_001", "SAMPLE_TOKEN_002", "SAMPLE_TOKEN_003", "SAMPLE_TOKEN_004"):
        assert token in texts[0]
    assert "SAMPLE_TOKEN_005" in texts[1] and "SAMPLE_TOKEN_006" in texts[1]
    for w, h in _sizes(res.artifacts[0].path):
        assert abs(w - 595.3) < 1.0 and abs(h - 841.9) < 1.0


def test_nup_2up_auto_orientation_is_landscape(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.nup", _params(sample_pdf, _out(tmp_path), pages_per_sheet=2, ranges="1-4")
    )
    assert res.artifacts[0].page_count == 2
    assert _sizes(res.artifacts[0].path)[0] == (841.9, 595.3)


def test_nup_rejects_excessive_margins(sample_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.nup", _params(sample_pdf, tmp_path, pages_per_sheet=9, margin_mm=50, gap_mm=50)
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-14 split fixed ---------------------------------------------------

def test_split_fixed_by_page_count(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.split_fixed", _params(sample_pdf, _out(tmp_path), pages_per_file=4)
    )
    assert res.payload["part_count"] == 2
    names = sorted(Path(a.path).name for a in res.artifacts)
    assert names == ["sample_part1_1-4.pdf", "sample_part2_5-6.pdf"]
    by_name = {Path(a.path).name: a for a in res.artifacts}
    assert _texts(by_name["sample_part1_1-4.pdf"].path) == [
        "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_002", "SAMPLE_TOKEN_003", "SAMPLE_TOKEN_004"
    ]
    assert _texts(by_name["sample_part2_5-6.pdf"].path) == ["SAMPLE_TOKEN_005", "SAMPLE_TOKEN_006"]


# ---- P-15 split odd/even ------------------------------------------------

def test_split_odd_even(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke("pdf.split_odd_even", _params(sample_pdf, _out(tmp_path)))
    by_name = {Path(a.path).name: a for a in res.artifacts}
    assert set(by_name) == {"sample_odd.pdf", "sample_even.pdf"}
    assert _texts(by_name["sample_odd.pdf"].path) == [
        "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_003", "SAMPLE_TOKEN_005"
    ]
    assert _texts(by_name["sample_even.pdf"].path) == [
        "SAMPLE_TOKEN_002", "SAMPLE_TOKEN_004", "SAMPLE_TOKEN_006"
    ]


def test_split_odd_even_single_page_has_only_odd_output(tmp_path: Path):
    one = make_pdf(tmp_path / "one.pdf", ["ONLY_PAGE"])
    res = _invoker().invoke("pdf.split_odd_even", _params(one, _out(tmp_path)))
    assert [Path(a.path).name for a in res.artifacts] == ["one_odd.pdf"]
    assert res.payload["even_pages"] == 0


# ---- P-12 split by bookmarks -------------------------------------------

def _bookmarked_pdf(tmp_path: Path) -> Path:
    base = make_pdf(tmp_path / "base.pdf", [f"CH_PAGE_{i}" for i in range(1, 7)])
    reader = pypdf.PdfReader(str(base))
    writer = pypdf.PdfWriter(clone_from=reader)
    writer.add_outline_item("Chapter 1", 0)
    chapter2 = writer.add_outline_item("Chapter 2", 2)
    writer.add_outline_item("Section 2.1", 3, parent=chapter2)
    writer.add_outline_item("Chapter 3", 4)
    target = tmp_path / "bookmarked.pdf"
    with open(target, "wb") as fh:
        writer.write(fh)
    return target


def test_split_by_bookmarks_level_one(tmp_path: Path):
    pdf = _bookmarked_pdf(tmp_path)
    res = _invoker().invoke("pdf.split_bookmarks", _params(pdf, _out(tmp_path), level=1))
    assert res.payload["chapter_count"] == 3
    by_name = {Path(a.path).name: a for a in res.artifacts}
    assert set(by_name) == {
        "bookmarked_01_Chapter_1.pdf",
        "bookmarked_02_Chapter_2.pdf",
        "bookmarked_03_Chapter_3.pdf",
    }
    assert _texts(by_name["bookmarked_01_Chapter_1.pdf"].path) == ["CH_PAGE_1", "CH_PAGE_2"]
    assert _texts(by_name["bookmarked_02_Chapter_2.pdf"].path) == ["CH_PAGE_3", "CH_PAGE_4"]
    assert _texts(by_name["bookmarked_03_Chapter_3.pdf"].path) == ["CH_PAGE_5", "CH_PAGE_6"]


def test_split_by_bookmarks_nested_level_and_missing_level(tmp_path: Path):
    pdf = _bookmarked_pdf(tmp_path)
    res = _invoker().invoke("pdf.split_bookmarks", _params(pdf, _out(tmp_path), level=2))
    assert res.payload["chapter_count"] == 1
    assert _texts(res.artifacts[0].path) == ["CH_PAGE_4", "CH_PAGE_5", "CH_PAGE_6"]

    plain = make_pdf(tmp_path / "plain.pdf", ["P1", "P2"])
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.split_bookmarks", _params(plain, _out(tmp_path), level=1))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# ---- P-13 split by size -------------------------------------------------

def _heavy_pdf(tmp_path: Path, pages: int = 5) -> Path:
    # Long text streams make per-page size measurable and deterministic.
    return make_pdf(tmp_path / "heavy.pdf", [f"PAGE_{i}_" + "X" * 3000 for i in range(1, pages + 1)])


def test_split_by_size_respects_limit_and_covers_all_pages(tmp_path: Path):
    pdf = _heavy_pdf(tmp_path)
    limit_mb = 0.012
    res = _invoker().invoke(
        "pdf.split_size", _params(pdf, _out(tmp_path), max_size_mb=limit_mb)
    )
    assert res.payload["part_count"] >= 2
    limit_bytes = int(limit_mb * 1024 * 1024)
    collected: list[str] = []
    for artifact in sorted(res.artifacts, key=lambda a: Path(a.path).name):
        size = Path(artifact.path).stat().st_size
        assert size <= limit_bytes or Path(artifact.path).name in res.payload["oversize_parts"]
        collected.extend(_texts(artifact.path))
    assert collected == [f"PAGE_{i}_" + "X" * 3000 for i in range(1, 6)]


def test_split_by_size_flags_single_oversize_page(tmp_path: Path):
    pdf = _heavy_pdf(tmp_path, pages=2)
    res = _invoker().invoke("pdf.split_size", _params(pdf, _out(tmp_path), max_size_mb=0.001))
    assert res.payload["part_count"] == 2
    assert len(res.payload["oversize_parts"]) == 2


# ---- P-17 interleave ----------------------------------------------------

def test_interleave_alternates_pages(tmp_path: Path):
    a = make_pdf(tmp_path / "a.pdf", ["A1", "A2", "A3"])
    b = make_pdf(tmp_path / "b.pdf", ["B1", "B2"])
    out = _out(tmp_path)
    res = _invoker().invoke(
        "pdf.interleave",
        {
            "first": {"path": str(a)},
            "second": {"path": str(b)},
            "output": {"directory": str(out), "conflict": "auto_rename"},
        },
    )
    assert res.artifacts[0].page_count == 5
    assert _texts(res.artifacts[0].path) == ["A1", "B1", "A2", "B2", "A3"]
    assert Path(res.artifacts[0].path).name == "a_interleaved.pdf"


def test_interleave_start_with_second_and_ranges(tmp_path: Path):
    a = make_pdf(tmp_path / "a.pdf", ["A1", "A2", "A3"])
    b = make_pdf(tmp_path / "b.pdf", ["B1", "B2", "B3"])
    res = _invoker().invoke(
        "pdf.interleave",
        {
            "first": {"path": str(a)},
            "second": {"path": str(b)},
            "ranges_first": "1-2",
            "ranges_second": "2-3",
            "start_with": "second",
            "output": {"directory": str(_out(tmp_path)), "conflict": "auto_rename"},
        },
    )
    assert _texts(res.artifacts[0].path) == ["B2", "A1", "B3", "A2"]
    assert res.payload["pages_from_first"] == 2
    assert res.payload["pages_from_second"] == 2


# ---- M-02 metadata ------------------------------------------------------

def test_set_metadata_updates_fields_and_keeps_others(sample_pdf: Path, tmp_path: Path):
    res = _invoker().invoke(
        "pdf.set_metadata",
        _params(sample_pdf, _out(tmp_path), title="新标题", author="张三", keywords="pdf,工具"),
    )
    reader = pypdf.PdfReader(res.artifacts[0].path)
    meta = reader.metadata
    assert meta["/Title"] == "新标题"
    assert meta["/Author"] == "张三"
    assert meta["/Keywords"] == "pdf,工具"
    assert meta["/Creator"] == "PDF Toolbox Synthetic Generator 1.0"
    assert len(reader.pages) == 6
    assert Path(res.artifacts[0].path).name == "sample_metadata.pdf"


def test_set_metadata_clear_existing(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    res = _invoker().invoke(
        "pdf.set_metadata",
        _params(sample_pdf, out, clear_existing=True, title="Only Title", filename="cleared.pdf"),
    )
    meta = pypdf.PdfReader(res.artifacts[0].path).metadata
    assert meta["/Title"] == "Only Title"
    assert "/Author" not in meta and "/Creator" not in meta

    res2 = _invoker().invoke(
        "pdf.set_metadata",
        _params(sample_pdf, out, clear_existing=True, filename="empty.pdf"),
    )
    assert pypdf.PdfReader(res2.artifacts[0].path).metadata in (None, {})
    assert _texts(res2.artifacts[0].path)[0] == "SAMPLE_TOKEN_001"
