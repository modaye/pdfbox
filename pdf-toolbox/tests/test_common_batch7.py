"""P-24 / C-09 / M-03 / S-21 / M-17: header/footer, TIFF/BMP, structure report, hash, cover."""
from __future__ import annotations

import hashlib
import json
import unicodedata
import zlib
from pathlib import Path

import pypdf
import pytest
from PySide6.QtGui import QImage, QImageReader

from corpus.generate import make_pdf
from pdf_toolbox.application.invoker import ToolInvoker
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.engines.pypdf_adapter import PypdfAdapter
from pdf_toolbox.engines.router import EngineRouter
from pdf_toolbox.tools import build_registry


def _invoker() -> ToolInvoker:
    return ToolInvoker(build_registry(), EngineRouter([PypdfAdapter()]))


def _out(tmp_path: Path) -> Path:
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    return out


def _params(sample_pdf: Path, out_dir: Path, **extra):
    return {
        "source": {"path": str(sample_pdf)},
        "output": {"directory": str(out_dir), "conflict": "auto_rename"},
        **extra,
    }


def _texts(path: str | Path) -> list[str]:
    reader = pypdf.PdfReader(str(path))
    return [
        unicodedata.normalize("NFKC", " ".join((p.extract_text() or "").split()))
        for p in reader.pages
    ]


def _tiff_frames(path: Path) -> list[QImage]:
    reader = QImageReader(str(path))
    count = reader.imageCount()
    assert count >= 1
    frames = []
    for i in range(count):
        if i > 0 and not reader.jumpToImage(i):
            break
        img = reader.read()
        assert not img.isNull(), f"failed decoding frame {i}: {reader.errorString()}"
        frames.append(img.copy())
    return frames


# --- P-24 header/footer ---------------------------------------------------


def test_header_footer_variables_and_metadata(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    res = _invoker().invoke(
        "pdf.header_footer",
        _params(
            sample_pdf,
            out,
            header_text="标题:{title}",
            footer_text="Page {page} / {total}",
            alignment="right",
        ),
    )
    path = Path(res.artifacts[0].path)
    assert res.status == "succeeded"
    assert res.payload["header_pages"] == list(range(1, 7))
    assert res.payload["footer_pages"] == list(range(1, 7))
    texts = _texts(path)
    assert "标题" in texts[0] and "M0 Synthetic Sample" in texts[0]
    assert "Page 1 / 6" in texts[0]
    assert "Page 6 / 6" in texts[5]
    assert "SAMPLE_TOKEN_001" in texts[0]


def test_header_footer_odd_even_skip_first_and_ranges(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    res = _invoker().invoke(
        "pdf.header_footer",
        _params(
            sample_pdf,
            out,
            header_text="ODD {page}",
            even_header_text="EVEN {page}",
            odd_even_different=True,
            skip_first=True,
            ranges="2-5",
        ),
    )
    assert res.payload["header_pages"] == [2, 3, 4, 5]
    texts = _texts(res.artifacts[0].path)
    assert "EVEN 2" in texts[1]
    assert "ODD 3" in texts[2]
    assert "EVEN 4" in texts[3]
    assert "ODD 5" in texts[4]
    assert "ODD 1" not in texts[0]
    assert "ODD 6" not in texts[5]


def test_header_footer_validation(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.header_footer", _params(sample_pdf, out))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.header_footer", _params(sample_pdf, out, header_text="{unknown}"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
    with pytest.raises(ToolError) as exc:
        _invoker().invoke("pdf.header_footer", _params(sample_pdf, out, header_text="x", color="not-a-color"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# --- C-09 TIFF / BMP ------------------------------------------------------


def test_to_tiff_multipage_and_grayscale_deflate(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    inv = _invoker()
    base = inv.invoke("pdf.to_tiff", _params(sample_pdf, out, dpi=72))
    frames = _tiff_frames(Path(base.artifacts[0].path))
    assert base.payload["multi_page"] is True
    assert base.payload["page_count"] == 6
    assert base.artifacts[0].media_type == "image/tiff"
    assert len(frames) == 6
    assert frames[0].width() == 595 and frames[0].height() == 842
    assert frames[0].pixelColor(10, 10) == frames[1].pixelColor(10, 10)
    # Baseline RGB TIFF: photometric=2 (RGB), 3 samples per pixel.
    import struct

    color_blob = Path(base.artifacts[0].path).read_bytes()
    c_ifd = struct.unpack_from("<I", color_blob, 4)[0]
    c_tags = {
        tag: value
        for i in range(struct.unpack_from("<H", color_blob, c_ifd)[0])
        for tag, _typ, _count, value in [
            struct.unpack_from("<HHII", color_blob, c_ifd + 2 + 12 * i)
        ]
    }
    assert c_tags[262] == 2 and c_tags[277] == 3

    compressed = inv.invoke(
        "pdf.to_tiff",
        _params(sample_pdf, out, dpi=72, grayscale=True, compression="deflate", filename="gray.tiff"),
    )
    raw = inv.invoke(
        "pdf.to_tiff",
        _params(sample_pdf, out, dpi=72, grayscale=True, filename="gray_raw.tiff"),
    )
    assert Path(compressed.artifacts[0].path).stat().st_size < Path(raw.artifacts[0].path).stat().st_size
    gframes = _tiff_frames(Path(compressed.artifacts[0].path))
    assert len(gframes) == 6
    assert gframes[0].allGray() is True
    # Parse the first IFD to verify Adobe Deflate (tag 259 == 8) and that the
    # strip decodes to exactly width * height grayscale bytes.
    import struct

    blob = Path(compressed.artifacts[0].path).read_bytes()
    first_ifd = struct.unpack_from("<I", blob, 4)[0]
    entry_count = struct.unpack_from("<H", blob, first_ifd)[0]
    tags = {}
    for i in range(entry_count):
        tag, typ, count, value = struct.unpack_from("<HHII", blob, first_ifd + 2 + 12 * i)
        tags[tag] = value
    assert tags[256] == 595 and tags[257] == 842
    assert tags[259] == 8
    assert tags[262] == 1  # BlackIsZero
    assert tags[277] == 1  # 1 sample per pixel
    strip = blob[tags[273] : tags[273] + tags[279]]
    assert len(zlib.decompress(strip)) == 595 * 842


def test_to_tiff_ranges_bmp_and_single_files(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    inv = _invoker()
    tiff_single = inv.invoke(
        "pdf.to_tiff", _params(sample_pdf, out, dpi=72, multi_page=False, ranges="1,3", filename="part.tiff")
    )
    assert len(tiff_single.artifacts) == 2
    assert [Path(a.path).name for a in tiff_single.artifacts] == ["part_p001.tiff", "part_p003.tiff"]
    assert len(_tiff_frames(Path(tiff_single.artifacts[0].path))) == 1

    bmp = inv.invoke("pdf.to_tiff", _params(sample_pdf, out, format="bmp", dpi=72, ranges="2-3", filename="scan.bmp"))
    assert len(bmp.artifacts) == 2
    assert bmp.artifacts[0].media_type == "image/bmp"
    for artifact in bmp.artifacts:
        img = QImage(str(artifact.path))
        assert not img.isNull()
        assert img.width() == 595


# --- M-03 structure report -----------------------------------------------


def test_structure_report_full_metadata(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    # Add an attachment so the report includes attachment_count == 1.
    note = tmp_path / "note.txt"
    note.write_text("hello", encoding="utf-8")
    attached = _invoker().invoke(
        "pdf.add_attachments", _params(sample_pdf, out, files=[str(note)], filename="with_attach.pdf")
    )
    res = _invoker().invoke("pdf.structure_report", _params(Path(attached.artifacts[0].path), out))
    report = json.loads(Path(res.artifacts[0].path).read_text(encoding="utf-8"))
    assert report["page_count"] == 6
    assert report["metadata"]["/Title"] == "M0 Synthetic Sample"
    assert report["bookmark_count"] >= 1
    assert report["attachment_count"] == 1
    assert report["encrypted"] is False
    assert report["encryption"] is None
    assert report["page_sizes_summary"] == {"595.0x842.0": 6}
    assert report["font_count"] >= 1
    assert report["form_field_count"] == 0
    assert res.payload["attachment_count"] == 1


def test_structure_report_encryption_algorithm_and_permissions(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    inv = _invoker()
    enc = inv.invoke(
        "pdf.encrypt",
        _params(sample_pdf, out, user_password="secret", permissions=["print", "extract"], filename="enc.pdf"),
    )
    enc_path = Path(enc.artifacts[0].path)
    with pytest.raises(ToolError) as exc:
        inv.invoke("pdf.structure_report", _params(enc_path, out, filename="bad.json"))
    assert exc.value.code == ErrorCode.PDF_ENCRYPTED_PASSWORD_REQUIRED

    res = inv.invoke("pdf.structure_report", _params(enc_path, out, password="secret", filename="enc_report.json"))
    report = json.loads(Path(res.artifacts[0].path).read_text(encoding="utf-8"))
    assert report["encrypted"] is True
    assert report["encryption"]["algorithm"] == "AES-256"
    assert report["encryption"]["filter"] == "Standard"
    assert report["encryption"]["permissions"]["print"] is True
    assert report["encryption"]["permissions"]["extract"] is True
    assert report["encryption"]["permissions"]["modify"] is False
    assert res.payload["encryption_algorithm"] == "AES-256"


# --- S-21 SHA-256 ---------------------------------------------------------


def test_hash_sha256_and_integrity_comparison(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    inv = _invoker()
    expected = hashlib.sha256(sample_pdf.read_bytes()).hexdigest()
    res = inv.invoke("pdf.hash", _params(sample_pdf, out, expected_sha256=expected.upper()))
    report = json.loads(Path(res.artifacts[0].path).read_text(encoding="utf-8"))
    assert report["sha256"] == expected
    assert report["integrity"] == "verified"
    assert res.payload["match"] is True

    mismatch = inv.invoke(
        "pdf.hash", _params(sample_pdf, out, expected_sha256="0" * 64, filename="mismatch.json")
    )
    assert mismatch.payload["integrity"] == "mismatch"
    assert mismatch.payload["match"] is False

    with pytest.raises(ToolError) as exc:
        inv.invoke("pdf.hash", _params(sample_pdf, out, expected_sha256="deadbeef"))
    assert exc.value.code == ErrorCode.INVALID_PARAMS


# --- M-17 cover image -----------------------------------------------------


def test_cover_image_width_format_page_and_grayscale(sample_pdf: Path, tmp_path: Path):
    out = _out(tmp_path)
    inv = _invoker()
    res = inv.invoke("pdf.cover_image", _params(sample_pdf, out, width_px=320, dpi=72))
    img = QImage(str(res.artifacts[0].path))
    assert res.payload["width"] == 320
    assert res.payload["page"] == 1
    assert img.width() == 320
    assert img.height() == round(842 * 320 / 595)
    assert str(res.artifacts[0].path).endswith(".png")

    jpg = inv.invoke(
        "pdf.cover_image",
        _params(sample_pdf, out, page=3, width_px=160, format="jpg", grayscale=True),
    )
    img2 = QImage(str(jpg.artifacts[0].path))
    assert jpg.payload["page"] == 3
    assert img2.width() == 160
    assert jpg.artifacts[0].media_type == "image/jpeg"
    assert str(jpg.artifacts[0].path).endswith("_cover_p003.jpg")

    with pytest.raises(ToolError) as exc:
        inv.invoke("pdf.cover_image", _params(sample_pdf, out, page=99))
    assert exc.value.code == ErrorCode.INVALID_PARAMS
