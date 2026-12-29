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



def test_file_list_picker_builds_json_array_field():
    from pdf_toolbox.desktop.bridge.form_state import build_fields

    schema = {
        "type": "object",
        "properties": {
            "inputs": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "source": {
                            "type": "object",
                            "properties": {"path": {"type": "string"}},
                        }
                    },
                },
            }
        },
        "required": ["inputs"],
    }
    ui_schema = {
        "type": "VerticalLayout",
        "elements": [
            {
                "type": "Control",
                "scope": "#/properties/inputs",
                "options": {"widget": "file-list-picker"},
            }
        ],
    }

    fields = build_fields(schema, ui_schema)
    assert len(fields) == 1
    assert fields[0].path == "inputs"
    assert fields[0].widget == "json"
    assert fields[0].field_type == "array"
    assert fields[0].value == []



def test_unknown_ui_widget_is_not_silently_treated_as_text():
    from pdf_toolbox.desktop.bridge.form_state import build_fields

    schema = {
        "type": "object",
        "properties": {"payload": {"type": "string"}},
    }
    ui_schema = {
        "type": "VerticalLayout",
        "elements": [
            {
                "type": "Control",
                "scope": "#/properties/payload",
                "options": {"widget": "future-custom-widget"},
            }
        ],
    }
    fields = build_fields(schema, ui_schema)
    assert len(fields) == 1
    assert fields[0].widget == "unsupported"



def test_form_state_round_trips_file_queue_array():
    import json
    from pdf_toolbox.desktop.bridge.form_state import FormState, build_fields

    schema = {
        "type": "object",
        "properties": {
            "inputs": {
                "type": "array",
                "items": {"type": "object"},
            }
        },
        "required": ["inputs"],
    }
    ui_schema = {
        "type": "VerticalLayout",
        "elements": [
            {
                "type": "Control",
                "scope": "#/properties/inputs",
                "options": {"widget": "file-list-picker"},
            }
        ],
    }
    state = FormState()
    state._model.reset(build_fields(schema, ui_schema))

    values = [
        {"source": {"path": "first.pdf"}, "ranges": "1-2"},
        {"source": {"path": "second.pdf"}},
    ]
    state.setField("inputs", json.dumps(values))
    assert json.loads(state.paramsJson()) == {"inputs": values}
    assert json.loads(state.fieldValue("inputs")) == values



def test_string_array_fields_use_comma_separated_list_widget():
    import json
    from pdf_toolbox.desktop.bridge.form_state import FormState, build_fields

    schema = {
        "type": "object",
        "properties": {
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "default": [],
            }
        },
    }
    ui_schema = {
        "type": "VerticalLayout",
        "elements": [{"type": "Control", "scope": "#/properties/keywords"}],
    }
    fields = build_fields(schema, ui_schema)
    assert fields[0].widget == "list"

    state = FormState()
    state._model.reset(fields)
    state.setField("keywords", "passport, tax id, account number")
    assert json.loads(state.paramsJson()) == {
        "keywords": ["passport", "tax id", "account number"]
    }
    assert state.fieldValue("keywords") == "passport, tax id, account number"
