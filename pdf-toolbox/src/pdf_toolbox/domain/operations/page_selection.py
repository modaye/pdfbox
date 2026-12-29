"""Page selection operation shared by split, extract, delete, insert and duplicate.

Pure domain logic: 1-based inclusive page numbers, no PDF library imports.
"""
from __future__ import annotations

from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.domain.value_objects import parse_page_ranges


def resolve_pages(spec: str, total_pages: int) -> list[int]:
    """Resolve a range spec like '1-3,5' into ordered 1-based page numbers."""
    try:
        ranges = parse_page_ranges(spec, total_pages)
    except ValueError as exc:
        raise ToolError(ErrorCode.INVALID_PARAMS, str(exc)) from exc
    return [page for r in ranges for page in range(r.start, r.end + 1)]


def complement_pages(selected: list[int], total_pages: int) -> list[int]:
    """Pages to keep when the user asks to delete `selected`."""
    excluded = set(selected)
    return [p for p in range(1, total_pages + 1) if p not in excluded]


def all_pages(total_pages: int) -> list[int]:
    return list(range(1, total_pages + 1))
