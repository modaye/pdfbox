"""C-05 / Z-02 / Q-01: text extraction, lossless compression, structure validation."""
from __future__ import annotations

from pathlib import Path

from pdf_toolbox.application.invoker import ToolInvoker
from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.tools import build_registry


def _invoker() -> ToolInvoker:
    return ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))


def test_extract_text_to_txt(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.extract_text",
        {
            "source": {"path": str(sample_pdf)},
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    assert len(res.artifacts) == 1
    artifact = res.artifacts[0]
    assert artifact.media_type == "text/plain"
    assert Path(artifact.path).name == "sample.txt"
    text = Path(artifact.path).read_text(encoding="utf-8")
    assert "SAMPLE_TOKEN_001" in text and "SAMPLE_TOKEN_006" in text
    assert len(text.split("\f")) == 6
    assert res.engine_report.verification["sample.txt"]["verifier"] == "utf8_text"


def test_extract_text_layout_reading_order(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.extract_text",
        {
            "source": {"path": str(sample_pdf)},
            "reading_order": "layout",
            "output": {"directory": str(out), "conflict": "fail"},
            "filename": "layout.txt",
        },
    )
    text = Path(res.artifacts[0].path).read_text(encoding="utf-8")
    assert "SAMPLE_TOKEN_001" in text and "SAMPLE_TOKEN_006" in text
    assert len(text.split("\f")) == 6


def test_lossless_compression_preserves_text_and_page_count(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.compress_lossless",
        {
            "source": {"path": str(sample_pdf)},
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    assert len(res.artifacts) == 1
    assert res.artifacts[0].page_count == 6
    assert res.engine_report.verification["sample_optimized.pdf"]["verifier"] == "pypdfium2"
    from test_page_tools import _texts
    assert _texts(res.artifacts[0].path) == [f"SAMPLE_TOKEN_{i:03d}" for i in range(1, 7)]
    assert res.payload["input_bytes"] > 0


def test_validate_structure_on_valid_and_corrupt_pdf(sample_pdf: Path, tmp_path: Path):
    invoker = _invoker()
    ok = invoker.invoke("pdf.validate_structure", {"source": {"path": str(sample_pdf)}})
    assert ok.payload["valid"] is True
    assert ok.payload["page_count"] == 6
    assert all(ok.payload["checks"].values())

    corrupt = tmp_path / "broken.pdf"
    corrupt.write_bytes(b"%PDF-1.4\nnot a valid pdf\n%%EOF")
    bad = invoker.invoke("pdf.validate_structure", {"source": {"path": str(corrupt)}})
    assert bad.payload["valid"] is False
    assert bad.payload["issues"]
