"""Shared value objects and page-range semantics.

Page numbers are user-visible 1-based inclusive integers everywhere in the
domain/application layers; conversion to 0-based library indices happens only
inside Engine Adapters.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class InputDocument(StrictModel):
    path: str = Field(min_length=1, description="本地 PDF 文件路径")
    password_ref: str | None = Field(
        default=None,
        description="受操作系统保护的密钥引用，不保存明文密码",
    )


class OutputPolicy(StrictModel):
    directory: str = Field(min_length=1, description="新输出文件所在目录")
    conflict: Literal["fail", "auto_rename", "replace_with_backup"] = Field(
        default="fail",
        description="目标文件已存在时的处理策略",
    )


class PageRange(StrictModel):
    start: int = Field(ge=1, description="起始页码（从 1 开始，含该页）")
    end: int = Field(ge=1, description="结束页码（含该页）")


def parse_page_ranges(spec: str, total_pages: int) -> list[PageRange]:
    """Parse '1-3,5,8-10' into validated 1-based inclusive ranges.

    Rejects empty segments, reversed ranges, duplicates, overlaps and
    out-of-bounds values at planning time rather than mid-execution.
    """
    if not spec or not spec.strip():
        raise ValueError("PAGE_RANGE_EMPTY: page range must not be empty")
    if total_pages < 1:
        raise ValueError("PAGE_COUNT_INVALID: document has no pages")

    ranges: list[PageRange] = []
    seen: set[int] = set()
    for raw in spec.split(","):
        part = raw.strip()
        if not part:
            raise ValueError("PAGE_RANGE_EMPTY: empty segment in page range")
        if "-" in part:
            pieces = part.split("-")
            if len(pieces) != 2 or not all(p.strip().isdigit() for p in pieces):
                raise ValueError(f"PAGE_RANGE_INVALID: invalid segment {part!r}")
            start, end = int(pieces[0].strip()), int(pieces[1].strip())
        elif part.isdigit():
            start = end = int(part)
        else:
            raise ValueError(f"PAGE_RANGE_INVALID: invalid segment {part!r}")

        if start > end:
            raise ValueError(f"PAGE_RANGE_REVERSED: {start}-{end}")
        if end > total_pages:
            raise ValueError(f"PAGE_RANGE_OUT_OF_BOUNDS: {start}-{end} > {total_pages}")
        for page in range(start, end + 1):
            if page in seen:
                raise ValueError(f"PAGE_RANGE_OVERLAP: page {page} appears more than once")
            seen.add(page)
        ranges.append(PageRange(start=start, end=end))
    return ranges
