"""Non-destructive file commit with same-volume staging and a commit journal.

Scope: single-file atomic replace is supported. Multi-output commits use a
staging directory and per-output journal entries; we never claim filesystem-level
global atomicity across multiple paths or volumes.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from pdf_toolbox.domain.documents import DocumentFingerprint
from pdf_toolbox.domain.errors import ErrorCode, ToolError

JOURNAL_NAME = ".pdf-toolbox-journal.json"


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def capture_fingerprint(path: str | Path) -> DocumentFingerprint:
    p = Path(path)
    st = p.stat()
    return DocumentFingerprint(sha256=sha256_file(p), size_bytes=st.st_size, mtime_ns=st.st_mtime_ns)


@dataclass
class CommitItem:
    staged_path: str
    target_path: str
    state: Literal["prepared", "promoting", "promoted", "rollback_pending", "committed"] = "prepared"
    backup_path: str | None = None


@dataclass
class TransactionManifest:
    transaction_id: str
    items: list[CommitItem] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "transaction_id": self.transaction_id,
            "items": [vars(i) for i in self.items],
        }

    @classmethod
    def from_dict(cls, data: dict) -> TransactionManifest:
        return cls(
            transaction_id=data["transaction_id"],
            items=[CommitItem(**i) for i in data.get("items", [])],
        )


class FileTransaction:
    def __init__(self, transaction_id: str, journal_path: Path) -> None:
        self.transaction_id = transaction_id
        self.journal_path = journal_path
        self.manifest = TransactionManifest(transaction_id)

    def _save_journal(self) -> None:
        tmp = self.journal_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.manifest.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.journal_path)

    @staticmethod
    def _same_volume(a: Path, b: Path) -> bool:
        return Path(os.path.splitdrive(str(a.resolve()))[0]) == Path(os.path.splitdrive(str(b.resolve()))[0])

    def prepare(self, staged_path: str | Path, target_path: str | Path) -> None:
        staged, target = Path(staged_path), Path(target_path)
        if not self._same_volume(staged, target):
            raise ToolError(
                ErrorCode.OUTPUT_VALIDATION_FAILED,
                "staging and target must reside on the same filesystem volume",
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        self.manifest.items.append(CommitItem(str(staged), str(target)))
        self._save_journal()

    def commit_all(
        self,
        source_fingerprints: list[DocumentFingerprint],
        current_fingerprints: list[DocumentFingerprint],
        conflict: Literal["fail", "auto_rename", "replace_with_backup"] = "fail",
    ) -> list[str]:
        """Validate sources, resolve conflicts, then promote all staged items."""
        if source_fingerprints != current_fingerprints:
            raise ToolError(
                ErrorCode.INPUT_CHANGED_DURING_TASK,
                "source document changed during task; output was not committed",
            )

        resolved_targets: list[str] = []
        for item in self.manifest.items:
            target = Path(item.target_path)
            if target.exists():
                if conflict == "fail":
                    raise ToolError(
                        ErrorCode.OUTPUT_CONFLICT,
                        f"target already exists: {target.name}",
                    )
                if conflict == "auto_rename":
                    stem, suffix, idx = target.stem, target.suffix, 2
                    while target.exists():
                        target = target.with_name(f"{stem}_{idx}{suffix}")
                        idx += 1
                    item.target_path = str(target)
                elif conflict == "replace_with_backup":
                    backup = target.with_name(f"{target.name}.bak.{self.transaction_id}")
                    shutil.copy2(target, backup)
                    item.backup_path = str(backup)
            resolved_targets.append(item.target_path)
        self._save_journal()

        for item in self.manifest.items:
            item.state = "promoting"
            self._save_journal()
            os.replace(item.staged_path, item.target_path)
            item.state = "promoted"
            self._save_journal()

        for item in self.manifest.items:
            item.state = "committed"
        self._save_journal()
        return resolved_targets

    def rollback(self) -> None:
        """Restore backups for promoted items; idempotent."""
        for item in self.manifest.items:
            if item.state in ("promoted", "rollback_pending"):
                if item.backup_path and Path(item.backup_path).exists():
                    os.replace(item.backup_path, item.target_path)
                elif Path(item.target_path).exists():
                    Path(item.target_path).unlink()
                item.state = "prepared"
        self._save_journal()

    def recover(self) -> str:
        """Reconcile journal against real files on startup. Returns final state."""
        if not self.journal_path.exists():
            return "none"
        self.manifest = TransactionManifest.from_dict(
            json.loads(self.journal_path.read_text(encoding="utf-8"))
        )
        states = {i.state for i in self.manifest.items}
        if states == {"committed"}:
            return "committed"
        if "promoting" in states or "rollback_pending" in states:
            # The exact state is ambiguous; never delete a possibly unique user file.
            return "recovery_required"
        if "promoted" in states:
            return "recovery_required"
        self.journal_path.unlink(missing_ok=True)
        return "rollback_completed"
