"""P-02 pdf.split: multi-output transaction, independent verification, boundaries."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pdf_toolbox.application.invoker import AuthorizationContext, ToolInvoker
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.tools import build_registry


def _invoker() -> ToolInvoker:
    return ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))


def _params(sample_pdf: Path, out_dir: Path, ranges: str, **kw):
    return {
        "source": {"path": str(sample_pdf)},
        "ranges": ranges,
        "output": {"directory": str(out_dir), "conflict": kw.pop("conflict", "fail")},
        **kw,
    }


def test_split_produces_verified_artifacts_and_preserves_source(sample_pdf: Path, tmp_path: Path):
    import hashlib

    before = hashlib.sha256(sample_pdf.read_bytes()).hexdigest()
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    result = _invoker().invoke("pdf.split", _params(sample_pdf, out_dir, "1-3,5"))

    assert result.status == "succeeded"
    assert len(result.artifacts) == 2
    assert [a.page_count for a in result.artifacts] == [3, 1]
    assert all(a.committed for a in result.artifacts)
    assert [Path(a.path).name for a in result.artifacts] == [
        "sample_part1_1-3.pdf",
        "sample_part2_5-5.pdf",
    ]
    assert hashlib.sha256(sample_pdf.read_bytes()).hexdigest() == before
    assert not list(out_dir.glob(".pdf-toolbox-*"))  # staging cleaned
    for artifact in result.artifacts:
        assert result.engine_report.verification[Path(artifact.path).name]["verifier"] == "pypdfium2"


@pytest.mark.parametrize("ranges", ["", "3-1", "1-9", "1-3,2-4", "1,,3", "abc"])
def test_split_rejects_invalid_ranges_at_planning_time(sample_pdf: Path, tmp_path: Path, ranges: str):
    try:
        _invoker().invoke("pdf.split", _params(sample_pdf, tmp_path, ranges))
    except ToolError as exc:
        assert exc.code == ErrorCode.INVALID_PARAMS
    else:
        raise AssertionError(f"expected planning error for {ranges!r}")


def test_split_conflict_policies(sample_pdf: Path, tmp_path: Path):
    invoker = _invoker()
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    first = invoker.invoke("pdf.split", _params(sample_pdf, out_dir, "1-2", name_template="part{index}.pdf"))
    assert Path(first.artifacts[0].path).name == "part1.pdf"

    with pytest.raises(ToolError) as exc:
        invoker.invoke("pdf.split", _params(sample_pdf, out_dir, "1-2", name_template="part{index}.pdf"))
    assert exc.value.code == ErrorCode.OUTPUT_CONFLICT

    renamed = invoker.invoke(
        "pdf.split",
        _params(sample_pdf, out_dir, "1-2", name_template="part{index}.pdf", conflict="auto_rename"),
    )
    assert Path(renamed.artifacts[0].path).name == "part1_2.pdf"

    with pytest.raises(ToolError) as exc2:
        invoker.invoke(
            "pdf.split",
            _params(sample_pdf, out_dir, "1-2", name_template="part{index}.pdf", conflict="replace_with_backup"),
        )
    assert exc2.value.code == ErrorCode.POLICY_DENIED

    replaced = invoker.invoke(
        "pdf.split",
        _params(sample_pdf, out_dir, "1-2", name_template="part{index}.pdf", conflict="replace_with_backup"),
        authorization=AuthorizationContext(allow_overwrite=True),
    )
    assert Path(replaced.artifacts[0].path).name == "part1.pdf"
    assert list(out_dir.glob("part1.pdf.bak.*"))


def test_ui_schema_and_json_schema_export():
    tool = _invoker().registry.get("pdf.split")
    data = json.dumps(tool.json_schema()) + json.dumps(dict(tool.ui_schema))
    assert "ranges" in data and "page-range-picker" in data
