"""P0 page-structure tools: semantic golden tests over shared Operations."""
from __future__ import annotations

from pathlib import Path

import pypdf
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


def _params(sample_pdf: Path, out_dir: Path, **extra):
    return {
        "source": {"path": str(sample_pdf)},
        "output": {"directory": str(out_dir), "conflict": "auto_rename"},
        **extra,
    }


def test_merge_multiple_sources_with_ranges(sample_pdf: Path, tmp_path: Path):
    other = make_pdf(tmp_path / "other.pdf", ["OTHER_TOKEN_1", "OTHER_TOKEN_2", "OTHER_TOKEN_3"])
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.merge",
        {
            "inputs": [
                {"source": {"path": str(sample_pdf)}, "ranges": "1-3"},
                {"source": {"path": str(other)}, "ranges": "2-3"},
            ],
            "output": {"directory": str(out), "conflict": "fail"},
            "filename": "joined.pdf",
        },
    )
    assert len(res.artifacts) == 1
    assert res.artifacts[0].page_count == 5
    assert _texts(res.artifacts[0].path) == [
        "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_002", "SAMPLE_TOKEN_003",
        "OTHER_TOKEN_2", "OTHER_TOKEN_3",
    ]


def test_extract_selected_pages(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke("pdf.extract", _params(sample_pdf, out, ranges="2,4-5"))
    assert res.artifacts[0].page_count == 3
    assert _texts(res.artifacts[0].path) == [
        "SAMPLE_TOKEN_002", "SAMPLE_TOKEN_004", "SAMPLE_TOKEN_005"
    ]
    assert Path(res.artifacts[0].path).name == "sample_extract.pdf"


def test_delete_pages_complement(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke("pdf.delete_pages", _params(sample_pdf, out, ranges="2-3,6"))
    assert res.artifacts[0].page_count == 3
    assert _texts(res.artifacts[0].path) == [
        "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_004", "SAMPLE_TOKEN_005"
    ]


def test_delete_all_pages_is_rejected(sample_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.delete_pages", _params(sample_pdf, tmp_path, ranges="1-6"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


def test_insert_page_at_position(sample_pdf: Path, tmp_path: Path):
    other = make_pdf(tmp_path / "other.pdf", ["OTHER_TOKEN_1", "OTHER_TOKEN_2"])
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.insert",
        {
            "source": {"path": str(sample_pdf)},
            "insert_from": {"path": str(other)},
            "position": 1,
            "ranges": "1",
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    assert res.artifacts[0].page_count == 7
    assert _texts(res.artifacts[0].path)[:3] == [
        "SAMPLE_TOKEN_001", "OTHER_TOKEN_1", "SAMPLE_TOKEN_002"
    ]


def test_insert_position_out_of_bounds(sample_pdf: Path, tmp_path: Path):
    other = make_pdf(tmp_path / "other.pdf", ["OTHER_TOKEN_1"])
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.insert",
            {
                "source": {"path": str(sample_pdf)},
                "insert_from": {"path": str(other)},
                "position": 99,
                "output": {"directory": str(tmp_path), "conflict": "fail"},
            },
        )
    assert exc.value.code == ErrorCode.INVALID_PARAMS


def test_rotate_all_and_selected_pages(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke("pdf.rotate", _params(sample_pdf, out, angle=90))
    writer_in = pypdf.PdfReader(res.artifacts[0].path)
    assert all(int(p.get("/Rotate", 0)) == 90 for p in writer_in.pages)

    res2 = _invoker().invoke(
        "pdf.rotate", _params(sample_pdf, out, angle=180, ranges="2-3", filename="rot_subset.pdf")
    )
    pages = pypdf.PdfReader(res2.artifacts[0].path).pages
    assert [int(p.get("/Rotate", 0)) for p in pages] == [0, 180, 180, 0, 0, 0]


def test_duplicate_pages_appends_copies(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke("pdf.duplicate_pages", _params(sample_pdf, out, ranges="1,3", times=2))
    assert res.artifacts[0].page_count == 10
    assert _texts(res.artifacts[0].path)[6:] == [
        "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_003",
        "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_003",
    ]


def test_merge_preserves_bookmarks_and_form_fields(tmp_path: Path):
    a = make_pdf(tmp_path / "a.pdf", ["A1", "A2"], bookmarks=True, with_form=True)
    b = make_pdf(tmp_path / "b.pdf", ["B1", "B2"], bookmarks=True, with_form=True)
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.merge",
        {
            "inputs": [{"source": {"path": str(a)}}, {"source": {"path": str(b)}}],
            "output": {"directory": str(out), "conflict": "fail"},
            "filename": "with_features.pdf",
        },
    )
    merged = pypdf.PdfReader(res.artifacts[0].path)
    assert len(merged.outline) == 2
    assert "field1" in (merged.get_fields() or {})
    assert (merged.get_fields() or {})["field1"]["/V"] == "HELLO"


def test_duplicate_pages_at_specified_position(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.duplicate_pages",
        _params(sample_pdf, out, ranges="1", times=1, position=1),
    )
    assert _texts(res.artifacts[0].path) == [
        "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_001", "SAMPLE_TOKEN_002",
        "SAMPLE_TOKEN_003", "SAMPLE_TOKEN_004", "SAMPLE_TOKEN_005", "SAMPLE_TOKEN_006",
    ]


def test_all_tools_share_catalog_refs_and_operations():
    registry = build_registry()
    assert len(registry.list()) == 50
    ids = {t.id for t in registry.list()}
    assert ids == {
        "pdf.inspect", "pdf.split", "pdf.merge", "pdf.extract",
        "pdf.delete_pages", "pdf.insert", "pdf.rotate", "pdf.duplicate_pages",
        "pdf.extract_text", "pdf.compress_lossless", "pdf.validate_structure",
        "pdf.encrypt", "pdf.decrypt", "pdf.fill_form", "pdf.flatten_form",
        "pdf.reorder", "pdf.crop", "pdf.resize", "pdf.nup",
        "pdf.split_fixed", "pdf.split_odd_even", "pdf.split_bookmarks", "pdf.split_size",
        "pdf.interleave", "pdf.set_metadata", "pdf.to_images", "pdf.from_images",
        "pdf.watermark", "pdf.add_page_numbers", "pdf.add_text", "pdf.add_image",
        "pdf.compress_lossy", "pdf.booklet", "pdf.bates", "pdf.remove_blank_pages",
        "pdf.filter_pages", "pdf.scan_sensitive", "pdf.compress_preset",
        "pdf.extract_images", "pdf.sanitize", "pdf.stitch", "pdf.replace_pages",
        "pdf.extract_attachments", "pdf.add_attachments", "pdf.list_fonts",
        "pdf.header_footer", "pdf.to_tiff", "pdf.structure_report", "pdf.hash", "pdf.cover_image",
    }
    # Forty-seven distinct Operations back fifty tools (Tool != Operation != Engine)
    operations = {next(iter(t.requirements.operations)) for t in registry.list()}
    assert operations == {
        "inspect", "split_pages", "select_pages", "merge_documents", "rotate_pages",
        "extract_text", "compress_lossless", "validate_structure", "encrypt", "decrypt",
        "fill_form", "flatten_form", "reorder_pages", "crop_pages", "resize_pages", "nup",
        "split_fixed", "split_odd_even", "split_bookmarks", "split_size",
        "interleave", "set_metadata", "to_images", "from_images",
        "watermark", "add_page_numbers", "add_text", "add_image", "compress_lossy",
        "booklet", "bates", "remove_blank_pages", "filter_pages", "scan_sensitive",
        "compress_preset", "extract_images", "sanitize", "stitch", "replace_pages",
        "extract_attachments", "add_attachments", "list_fonts",
        "header_footer", "to_tiff", "structure_report", "hash", "cover_image",
    }
