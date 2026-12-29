"""Paper sizes and unit conversions shared by layout tools.

Domain values are in millimetres (user-facing) and PDF points (engine-facing).
"""
from __future__ import annotations

from typing import Literal

MM_TO_PT = 72.0 / 25.4

PaperName = Literal["a4", "a3", "a5", "letter", "legal", "custom"]

# Portrait dimensions in millimetres.
PAPER_SIZES_MM: dict[str, tuple[float, float]] = {
    "a4": (210.0, 297.0),
    "a3": (297.0, 420.0),
    "a5": (148.0, 210.0),
    "letter": (215.9, 279.4),
    "legal": (215.9, 355.6),
}


def mm_to_pt(value_mm: float) -> float:
    return float(value_mm) * MM_TO_PT


def pt_to_mm(value_pt: float) -> float:
    return float(value_pt) / MM_TO_PT


def resolve_paper(
    paper: str,
    orientation: str = "portrait",
    custom_width_mm: float | None = None,
    custom_height_mm: float | None = None,
) -> tuple[float, float]:
    """Return (width_pt, height_pt) for a paper name or custom millimetre size."""
    if paper == "custom":
        if not custom_width_mm or not custom_height_mm:
            raise ValueError("PAPER_CUSTOM_INVALID: custom paper requires width and height in mm")
        if custom_width_mm <= 0 or custom_height_mm <= 0:
            raise ValueError("PAPER_CUSTOM_INVALID: custom paper dimensions must be positive")
        width_mm, height_mm = float(custom_width_mm), float(custom_height_mm)
    elif paper in PAPER_SIZES_MM:
        width_mm, height_mm = PAPER_SIZES_MM[paper]
    else:
        raise ValueError(f"PAPER_UNKNOWN: unsupported paper {paper!r}")

    if orientation == "landscape":
        width_mm, height_mm = height_mm, width_mm
    return mm_to_pt(width_mm), mm_to_pt(height_mm)
