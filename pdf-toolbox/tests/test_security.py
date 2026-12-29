"""S-01 / S-02 / S-03: AES-256 encryption, permission bits, decryption."""
from __future__ import annotations

from pathlib import Path

import pypdf
import pytest

from pdf_toolbox.application.invoker import ToolInvoker
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.tools import build_registry


def _invoker() -> ToolInvoker:
    return ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))


def test_encrypt_aes256_blocks_passwordless_open(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.encrypt",
        {
            "source": {"path": str(sample_pdf)},
            "user_password": "secret-open",
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    assert len(res.artifacts) == 1
    artifact = res.artifacts[0]
    assert artifact.page_count == 6

    report = res.engine_report.verification[Path(artifact.path).name]
    assert report["encrypted"] is True
    assert report["password_required"] is True
    assert "Standard" in report["algorithm"] or "AES" in report["algorithm"]

    reader = pypdf.PdfReader(artifact.path)
    assert reader.is_encrypted
    assert not reader.decrypt("wrong-password")
    assert reader.decrypt("secret-open")
    assert len(reader.pages) == 6
    assert "secret-open" not in str(res.payload)
    assert "secret-open" not in str(res.to_dict())


def test_encrypt_permission_bits(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    res = _invoker().invoke(
        "pdf.encrypt",
        {
            "source": {"path": str(sample_pdf)},
            "user_password": "open-123",
            "permissions": ["print", "accessibility"],
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    reader = pypdf.PdfReader(res.artifacts[0].path)
    assert reader.decrypt("open-123")
    perms = reader.user_access_permissions
    assert bool(perms & pypdf.constants.UserAccessPermissions.PRINT)
    assert bool(perms & pypdf.constants.UserAccessPermissions.EXTRACT_TEXT_AND_GRAPHICS)
    assert not bool(perms & pypdf.constants.UserAccessPermissions.MODIFY)
    assert not bool(perms & pypdf.constants.UserAccessPermissions.EXTRACT)


def test_encrypt_then_decrypt_roundtrip(sample_pdf: Path, tmp_path: Path):
    out = tmp_path / "out"
    out.mkdir()
    invoker = _invoker()
    enc = invoker.invoke(
        "pdf.encrypt",
        {
            "source": {"path": str(sample_pdf)},
            "user_password": "roundtrip",
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    enc_path = enc.artifacts[0].path
    dec = invoker.invoke(
        "pdf.decrypt",
        {
            "source": {"path": enc_path},
            "password": "roundtrip",
            "output": {"directory": str(out), "conflict": "fail"},
        },
    )
    assert dec.artifacts[0].page_count == 6
    dec_reader = pypdf.PdfReader(dec.artifacts[0].path)
    assert not dec_reader.is_encrypted
    assert [(p.extract_text() or "").strip() for p in dec_reader.pages] == [
        f"SAMPLE_TOKEN_{i:03d}" for i in range(1, 7)
    ]


def test_decrypt_wrong_password_returns_stable_error(sample_pdf: Path, tmp_path: Path):
    invoker = _invoker()
    enc = invoker.invoke(
        "pdf.encrypt",
        {
            "source": {"path": str(sample_pdf)},
            "user_password": "correct",
            "output": {"directory": str(tmp_path), "conflict": "fail"},
        },
    )
    with pytest.raises(ToolError) as exc:
        invoker.invoke(
            "pdf.decrypt",
            {
                "source": {"path": enc.artifacts[0].path},
                "password": "incorrect",
                "output": {"directory": str(tmp_path), "conflict": "auto_rename"},
            },
        )
    assert exc.value.code == ErrorCode.PDF_ENCRYPTED_PASSWORD_REQUIRED
