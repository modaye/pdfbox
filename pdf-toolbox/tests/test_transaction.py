"""FileTransaction journal and recovery behavior."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pdf_toolbox.transactions.file_tx import FileTransaction, capture_fingerprint


def test_recover_committed_journal(tmp_path: Path):
    staged = tmp_path / "staged.pdf"
    staged.write_bytes(b"%PDF-1.4 fake")
    target = tmp_path / "final.pdf"
    journal = tmp_path / ".pdf-toolbox-journal.json"

    tx = FileTransaction("tx-1", journal)
    tx.prepare(staged, target)
    assert tx.commit_all([], []) == [str(target)]
    assert target.read_bytes() == b"%PDF-1.4 fake"
    assert tx.recover() == "committed"


def test_recover_ambiguous_promotion_requires_user(tmp_path: Path):
    journal = tmp_path / ".pdf-toolbox-journal.json"
    journal.write_text(
        json.dumps(
            {
                "transaction_id": "tx-2",
                "items": [
                    {
                        "staged_path": str(tmp_path / "a.stage"),
                        "target_path": str(tmp_path / "a.pdf"),
                        "state": "promoting",
                        "backup_path": None,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    assert FileTransaction("tx-2", journal).recover() == "recovery_required"
    assert journal.exists()  # never silently delete an ambiguous state


def test_commit_rejects_changed_source_fingerprint(tmp_path: Path):
    src = tmp_path / "src.pdf"
    src.write_bytes(b"original")
    fp_before = capture_fingerprint(src)
    src.write_bytes(b"modified")
    fp_after = capture_fingerprint(src)

    staged = tmp_path / "staged.pdf"
    staged.write_bytes(b"out")
    tx = FileTransaction("tx-3", tmp_path / ".journal.json")
    tx.prepare(staged, tmp_path / "final.pdf")
    with pytest.raises(Exception) as exc:
        tx.commit_all([fp_before], [fp_after])
    assert "INPUT_CHANGED_DURING_TASK" in str(exc.value)
    assert not (tmp_path / "final.pdf").exists()
