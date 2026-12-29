"""Tool interaction profiles: how a tool is presented in the desktop UI.

Field-level rendering stays driven by Pydantic JSON Schema 2020-12 + JSON Forms
UI Schema. ``InteractionProfile`` only declares the workspace template and
high-level layout choices, so adding tools does not require bespoke screens.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any

TEMPLATES: tuple[str, ...] = (
    "simple_form",
    "page_selection",
    "multi_file_queue",
    "visual_editor",
    "conversion",
    "recognition",
    "security_workflow",
    "inspection",
)

# Non-tool surfaces used by the 294-item UI mapping table.
WORKSPACE_SURFACES: tuple[str, ...] = (
    "document_workspace",
    "shell",
    "batch_workspace",
    "task_center",
)

ALL_MAPPING_TEMPLATES: tuple[str, ...] = TEMPLATES + WORKSPACE_SURFACES

SOURCE_MODES: tuple[str, ...] = ("single_pdf", "multiple_pdf", "document_or_none", "none")
DOCUMENT_VIEWS: tuple[str, ...] = ("none", "single", "page_grid", "file_queue", "preview")
SELECTION_MODES: tuple[str, ...] = ("none", "pages", "ordered_files", "region", "fields")
PREVIEW_MODES: tuple[str, ...] = ("none", "live", "document_summary", "result")
PARAMETER_LAYOUTS: tuple[str, ...] = ("inspector", "inline", "wizard")
OUTPUT_MODES: tuple[str, ...] = ("new_file", "text", "report")
RESULT_PRESENTATIONS: tuple[str, ...] = ("artifact", "report", "comparison", "text")

_ALLOWED: dict[str, tuple[str, ...]] = {
    "template": TEMPLATES,
    "source_mode": SOURCE_MODES,
    "document_view": DOCUMENT_VIEWS,
    "selection_mode": SELECTION_MODES,
    "preview_mode": PREVIEW_MODES,
    "parameter_layout": PARAMETER_LAYOUTS,
    "output_mode": OUTPUT_MODES,
    "result_presentation": RESULT_PRESENTATIONS,
}


@dataclass(frozen=True)
class InteractionProfile:
    """Declarative UI contract for one tool (not an execution concern)."""

    template: str = "simple_form"
    source_mode: str = "single_pdf"
    document_view: str = "none"
    selection_mode: str = "none"
    preview_mode: str = "none"
    parameter_layout: str = "inspector"
    output_mode: str = "new_file"
    result_presentation: str = "artifact"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


DEFAULT_PROFILE = InteractionProfile()


def validate_profile(profile: InteractionProfile) -> InteractionProfile:
    if not isinstance(profile, InteractionProfile):
        raise TypeError(f"interaction must be InteractionProfile, got {type(profile)!r}")
    for field_name, allowed in _ALLOWED.items():
        value = getattr(profile, field_name)
        if value not in allowed:
            raise ValueError(
                f"invalid interaction.{field_name}={value!r}; expected one of {allowed}"
            )
    return profile


def _p(
    template: str,
    *,
    source_mode: str = "single_pdf",
    document_view: str = "none",
    selection_mode: str = "none",
    preview_mode: str = "none",
    parameter_layout: str = "inspector",
    output_mode: str = "new_file",
    result_presentation: str = "artifact",
) -> InteractionProfile:
    return validate_profile(
        InteractionProfile(
            template=template,
            source_mode=source_mode,
            document_view=document_view,
            selection_mode=selection_mode,
            preview_mode=preview_mode,
            parameter_layout=parameter_layout,
            output_mode=output_mode,
            result_presentation=result_presentation,
        )
    )


# Explicit interaction contract for every registered tool. Tools without an
# entry fall back to DEFAULT_PROFILE; tests require every registered tool to be
# listed here so UI behaviour never drifts silently.
PROFILES: dict[str, InteractionProfile] = {
    "pdf.inspect": _p(
        "inspection",
        document_view="single",
        preview_mode="result",
        output_mode="report",
        result_presentation="report",
    ),
    "pdf.validate_structure": _p(
        "inspection",
        document_view="single",
        preview_mode="result",
        output_mode="report",
        result_presentation="report",
    ),
    "pdf.rotate": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="live",
    ),
    "pdf.split": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.extract": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.delete_pages": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.duplicate_pages": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.insert": _p(
        "page_selection",
        source_mode="multiple_pdf",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.merge": _p(
        "multi_file_queue",
        source_mode="multiple_pdf",
        document_view="file_queue",
        selection_mode="ordered_files",
        preview_mode="document_summary",
    ),
    "pdf.encrypt": _p(
        "security_workflow",
        document_view="single",
    ),
    "pdf.decrypt": _p(
        "security_workflow",
        document_view="single",
    ),
    "pdf.compress_lossless": _p(
        "simple_form",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.extract_text": _p(
        "conversion",
        document_view="single",
        preview_mode="document_summary",
        output_mode="text",
        result_presentation="text",
    ),
    "pdf.fill_form": _p(
        "simple_form",
        document_view="single",
        selection_mode="fields",
    ),
    "pdf.flatten_form": _p(
        "simple_form",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.reorder": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="live",
    ),
    "pdf.crop": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="live",
    ),
    "pdf.resize": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="live",
    ),
    "pdf.nup": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.split_fixed": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.split_odd_even": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.split_bookmarks": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.split_size": _p(
        "page_selection",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.interleave": _p(
        "multi_file_queue",
        source_mode="multiple_pdf",
        document_view="file_queue",
        selection_mode="ordered_files",
        preview_mode="document_summary",
    ),
    "pdf.set_metadata": _p(
        "simple_form",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.to_images": _p(
        "conversion",
        document_view="single",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.from_images": _p(
        "conversion",
        source_mode="multiple_pdf",
        document_view="file_queue",
        selection_mode="ordered_files",
        preview_mode="document_summary",
    ),
    "pdf.watermark": _p(
        "visual_editor",
        document_view="single",
        selection_mode="none",
        preview_mode="live",
    ),
    "pdf.add_page_numbers": _p(
        "simple_form",
        document_view="single",
        selection_mode="none",
        preview_mode="live",
    ),
    "pdf.add_text": _p(
        "visual_editor",
        document_view="single",
        selection_mode="none",
        preview_mode="live",
    ),
    "pdf.add_image": _p(
        "visual_editor",
        document_view="single",
        selection_mode="none",
        preview_mode="live",
    ),
    "pdf.compress_lossy": _p(
        "simple_form",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.booklet": _p(
        "page_selection",
        document_view="page_grid",
        preview_mode="document_summary",
    ),
    "pdf.bates": _p(
        "simple_form",
        document_view="single",
        preview_mode="live",
    ),
    "pdf.remove_blank_pages": _p(
        "simple_form",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.filter_pages": _p(
        "page_selection",
        document_view="page_grid",
        preview_mode="document_summary",
    ),
    "pdf.scan_sensitive": _p(
        "inspection",
        document_view="single",
        preview_mode="result",
        output_mode="report",
        result_presentation="report",
    ),
    "pdf.compress_preset": _p(
        "simple_form",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.extract_images": _p(
        "conversion",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.sanitize": _p(
        "security_workflow",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.stitch": _p(
        "page_selection",
        document_view="page_grid",
        preview_mode="document_summary",
    ),
    "pdf.replace_pages": _p(
        "page_selection",
        source_mode="multiple_pdf",
        document_view="page_grid",
        selection_mode="pages",
        preview_mode="document_summary",
    ),
    "pdf.extract_attachments": _p(
        "conversion",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.add_attachments": _p(
        "simple_form",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.list_fonts": _p(
        "inspection",
        document_view="single",
        preview_mode="result",
        output_mode="report",
        result_presentation="report",
    ),
    "pdf.header_footer": _p(
        "simple_form",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.to_tiff": _p(
        "conversion",
        document_view="single",
        preview_mode="document_summary",
    ),
    "pdf.structure_report": _p(
        "inspection",
        document_view="single",
        preview_mode="result",
        output_mode="report",
        result_presentation="report",
    ),
    "pdf.hash": _p(
        "inspection",
        document_view="single",
        preview_mode="result",
        output_mode="report",
        result_presentation="report",
    ),
    "pdf.cover_image": _p(
        "conversion",
        document_view="single",
        preview_mode="document_summary",
    ),
}


def profile_for(tool_id: str) -> InteractionProfile:
    return PROFILES.get(tool_id, DEFAULT_PROFILE)


def apply_profile(tool: Any) -> Any:
    """Attach the declared interaction profile to a ToolDefinition."""
    return replace(tool, interaction=profile_for(tool.id))
