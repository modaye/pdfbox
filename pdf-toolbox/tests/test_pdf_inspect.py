"""M-01 pdf.inspect golden tests."""
from __future__ import annotations

from pathlib import Path

from pdf_toolbox.application.invoker import ToolInvoker
from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.tools import build_registry


def test_inspect_returns_metadata_and_profile(sample_pdf: Path):
    invoker = ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))
    result = invoker.invoke("pdf.inspect", {"source": {"path": str(sample_pdf)}})
    assert result.status == "succeeded"
    assert result.tool_id == "pdf.inspect"
    assert "M-01" in invoker.registry.get("pdf.inspect").catalog_refs
    assert result.payload["page_count"] == 6
    assert result.payload["pdf_version"].startswith("%PDF-1.4")
    assert result.payload["metadata"]["/Title"] == "M0 Synthetic Sample"
    assert result.payload["metadata"]["/Author"] == "Test Author"
    assert result.payload["page_sizes_pt"][0]["width"] == 595.0
    assert result.payload["bookmark_count"] == 1
    assert result.engine_report.engine_id == "pypdf"
    assert not result.artifacts


def test_inspect_missing_input_returns_stable_error(tmp_path: Path):
    from pdf_toolbox.domain.errors import ErrorCode, ToolError

    invoker = ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))
    try:
        invoker.invoke("pdf.inspect", {"source": {"path": str(tmp_path / "nope.pdf")}})
    except ToolError as exc:
        assert exc.code == ErrorCode.INPUT_NOT_FOUND
    else:
        raise AssertionError("expected ToolError")
