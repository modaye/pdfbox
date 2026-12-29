"""Document fingerprint and profile.

A DocumentProfile is a read-only description of observed evidence. Unknown is
distinct from False: absence of evidence must never be treated as absence of a
feature by the engine router.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Evidence = Literal[True, False, None]

Preservation = Literal[
    "guaranteed", "best_effort", "dropped", "unknown", "not_applicable", "invalidated"
]


@dataclass(frozen=True)
class DocumentFingerprint:
    sha256: str
    size_bytes: int
    mtime_ns: int


@dataclass(frozen=True)
class DocumentProfile:
    fingerprint: DocumentFingerprint
    pdf_version: str | None
    page_count: int | None
    encrypted: Evidence
    password_required: Evidence
    has_text: Evidence
    has_images: Evidence
    has_forms: Evidence
    has_signatures: Evidence
    has_bookmarks: Evidence
    has_attachments: Evidence
    probe_engine: str
    probe_engine_version: str
    structural_warnings: tuple[str, ...] = ()

    @classmethod
    def unknown(cls, fingerprint: DocumentFingerprint, engine_id: str, version: str, warning: str) -> "DocumentProfile":
        """Profile for an input whose structure could not be parsed at all."""
        return cls(
            fingerprint=fingerprint,
            pdf_version=None,
            page_count=None,
            encrypted=None,
            password_required=None,
            has_text=None,
            has_images=None,
            has_forms=None,
            has_signatures=None,
            has_bookmarks=None,
            has_attachments=None,
            probe_engine=engine_id,
            probe_engine_version=version,
            structural_warnings=(warning,),
        )
