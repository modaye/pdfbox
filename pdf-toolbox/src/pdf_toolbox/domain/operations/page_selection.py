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


def parse_page_order(spec: str, total_pages: int) -> list[int]:
    """Resolve an explicit page order like '3,1,2,4-6' into 1-based pages.

    Unlike ``resolve_pages`` this allows duplicates and arbitrary order, because
    reordering pages may legitimately repeat a page. Ranges are ascending and
    inclusive; out-of-bounds or malformed segments are rejected.
    """
    if not spec or not spec.strip():
        raise ToolError(ErrorCode.INVALID_PARAMS, "PAGE_ORDER_EMPTY: page order must not be empty")
    if total_pages < 1:
        raise ToolError(ErrorCode.INVALID_PARAMS, "PAGE_COUNT_INVALID: document has no pages")

    order: list[int] = []
    for raw in spec.split(","):
        part = raw.strip()
        if not part:
            raise ToolError(ErrorCode.INVALID_PARAMS, "PAGE_ORDER_EMPTY: empty segment in page order")
        if "-" in part:
            pieces = part.split("-")
            if len(pieces) != 2 or not all(p.strip().isdigit() for p in pieces):
                raise ToolError(ErrorCode.INVALID_PARAMS, f"PAGE_ORDER_INVALID: invalid segment {part!r}")
            start, end = int(pieces[0].strip()), int(pieces[1].strip())
            if start < 1 or end > total_pages:
                raise ToolError(
                    ErrorCode.INVALID_PARAMS,
                    f"PAGE_ORDER_OUT_OF_BOUNDS: {start}-{end} not within 1-{total_pages}",
                )
            if start > end:
                raise ToolError(ErrorCode.INVALID_PARAMS, f"PAGE_ORDER_REVERSED: {start}-{end}")
            order.extend(range(start, end + 1))
        elif part.isdigit():
            page = int(part)
            if page < 1 or page > total_pages:
                raise ToolError(
                    ErrorCode.INVALID_PARAMS,
                    f"PAGE_ORDER_OUT_OF_BOUNDS: page {page} not within 1-{total_pages}",
                )
            order.append(page)
        else:
            raise ToolError(ErrorCode.INVALID_PARAMS, f"PAGE_ORDER_INVALID: invalid segment {part!r}")
    return order
