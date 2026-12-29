"""Tool catalog: P0 representative tools sharing domain Operations."""
from __future__ import annotations

from pdf_toolbox.application.interaction import apply_profile
from pdf_toolbox.application.registry import ToolRegistry
from pdf_toolbox.tools import (
    pdf_compress_lossless,
    pdf_delete_pages,
    pdf_duplicate,
    pdf_extract,
    pdf_extract_text,
    pdf_decrypt,
    pdf_encrypt,
    pdf_fill_form,
    pdf_flatten_form,
    pdf_insert,
    pdf_inspect,
    pdf_merge,
    pdf_rotate,
    pdf_split,
    pdf_validate,
)

TOOLS = (
    pdf_inspect.TOOL,
    pdf_split.TOOL,
    pdf_merge.TOOL,
    pdf_extract.TOOL,
    pdf_delete_pages.TOOL,
    pdf_insert.TOOL,
    pdf_rotate.TOOL,
    pdf_duplicate.TOOL,
    pdf_extract_text.TOOL,
    pdf_encrypt.TOOL,
    pdf_decrypt.TOOL,
    pdf_fill_form.TOOL,
    pdf_flatten_form.TOOL,
    pdf_compress_lossless.TOOL,
    pdf_validate.TOOL,
)


def build_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for tool in TOOLS:
        registry.register(apply_profile(tool))
    return registry
