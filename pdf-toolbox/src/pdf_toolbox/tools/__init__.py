"""Tool catalog: page-structure, metadata and image-conversion tools."""
from __future__ import annotations

from pdf_toolbox.application.interaction import apply_profile
from pdf_toolbox.application.registry import ToolRegistry
from pdf_toolbox.tools import (
    pdf_add_image,
    pdf_add_page_numbers,
    pdf_add_text,
    pdf_compress_lossless,
    pdf_compress_lossy,
    pdf_crop,
    pdf_delete_pages,
    pdf_duplicate,
    pdf_extract,
    pdf_extract_text,
    pdf_decrypt,
    pdf_encrypt,
    pdf_fill_form,
    pdf_flatten_form,
    pdf_from_images,
    pdf_insert,
    pdf_inspect,
    pdf_interleave,
    pdf_merge,
    pdf_nup,
    pdf_reorder,
    pdf_resize,
    pdf_rotate,
    pdf_set_metadata,
    pdf_split,
    pdf_split_bookmarks,
    pdf_split_fixed,
    pdf_split_odd_even,
    pdf_split_size,
    pdf_to_images,
    pdf_validate,
    pdf_watermark,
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
    pdf_reorder.TOOL,
    pdf_crop.TOOL,
    pdf_resize.TOOL,
    pdf_nup.TOOL,
    pdf_split_fixed.TOOL,
    pdf_split_odd_even.TOOL,
    pdf_split_bookmarks.TOOL,
    pdf_split_size.TOOL,
    pdf_interleave.TOOL,
    pdf_set_metadata.TOOL,
    pdf_to_images.TOOL,
    pdf_from_images.TOOL,
    pdf_watermark.TOOL,
    pdf_add_page_numbers.TOOL,
    pdf_add_text.TOOL,
    pdf_add_image.TOOL,
    pdf_compress_lossy.TOOL,
)


def build_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for tool in TOOLS:
        registry.register(apply_profile(tool))
    return registry
