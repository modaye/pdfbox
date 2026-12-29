"""F-01 / F-02 / F-09: AcroForm fill and flatten."""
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


@pytest.fixture
def form_pdf(tmp_path: Path) -> Path:
    return make_pdf(tmp_path / "form.pdf", ["FORM_PAGE"], with_form=True)


def test_fill_text_checkbox_and_choice(form_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.fill_form",
        {
            "source": {"path": str(form_pdf)},
            "values": {"field1": "张三\n第二行", "checkbox1": "/Yes", "choice1": "Option B"},
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    assert res.status == "succeeded"
    fields = pypdf.PdfReader(res.artifacts[0].path).get_fields()
    assert fields["field1"]["/V"] == "张三\n第二行"
    assert fields["checkbox1"]["/V"] == "/Yes"
    assert fields["choice1"]["/V"] == "Option B"


def test_fill_unknown_field_fails(form_pdf: Path, tmp_path: Path):
    with pytest.raises(ToolError) as exc:
        _invoker().invoke(
            "pdf.fill_form",
            {
                "source": {"path": str(form_pdf)},
                "values": {"not_a_field": "x"},
                "output": {"directory": str(tmp_path), "conflict": "fail"},
            },
        )
    assert exc.value.code == ErrorCode.PDF_UNSUPPORTED_FEATURE


def test_flatten_form_removes_widgets_and_acroform(form_pdf: Path, tmp_path: Path):
    invoker = _invoker()
    out = tmp_path / "out"
    out.mkdir()
    filled = invoker.invoke(
        "pdf.fill_form",
        {
            "source": {"path": str(form_pdf)},
            "values": {"field1": "FLAT_VALUE", "checkbox1": "/Yes", "choice1": "Option B"},
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    flat = invoker.invoke(
        "pdf.flatten_form",
        {
            "source": {"path": str(filled.artifacts[0].path)},
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    reader = pypdf.PdfReader(flat.artifacts[0].path)
    assert reader.get_fields() in (None, {})
    assert "/AcroForm" not in reader.trailer["/Root"]
    assert not reader.pages[0].get("/Annots")
    assert flat.engine_report.verification[Path(flat.artifacts[0].path).name]["verifier"] == "pypdfium2"
