"""Synthetic PDF generator — zero external dependencies, fully controlled structure.

Produces PDF 1.4 files with known page count, Info metadata, text tokens and
optional bookmarks so golden tests can assert exact expected results.
"""
from __future__ import annotations

from pathlib import Path


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(
    path: str | Path,
    page_texts: list[str],
    title: str = "Synthetic Sample",
    author: str = "PDF Toolbox Test",
    bookmarks: bool = False,
    with_form: bool = False,
) -> Path:
    """Write a minimal valid PDF with one text token per page."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)

    objects: dict[int, bytes] = {}
    page_obj_ids: list[int] = []
    next_id = 5  # 1=Catalog, 2=Pages, 3=Info, 4=Font
    widget_ids = [next_id, next_id + 1, next_id + 2] if with_form else []
    if widget_ids:
        next_id += 3

    for text in page_texts:
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        page_obj_ids.append(page_id)
        stream = f"BT /F1 18 Tf 72 700 Td ({_escape(text)}) Tj ET\n".encode("ascii")
        objects[content_id] = (
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"endstream"
        )
        annots = ""
        if widget_ids and page_id == page_obj_ids[0]:
            annots = " /Annots [" + " ".join(f"{wid} 0 R" for wid in widget_ids) + "]"
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 4 0 R >> >> /Contents {content_id} 0 R{annots} >>"
        ).encode("ascii")

    kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>".encode("ascii")
    objects[3] = (
        f"<< /Title ({_escape(title)}) /Author ({_escape(author)}) "
        f"/Creator (PDF Toolbox Synthetic Generator 1.0) >>"
    ).encode("ascii")
    objects[4] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"

    catalog = b"<< /Type /Catalog /Pages 2 0 R"
    if bookmarks and page_obj_ids:
        outlines_id = next_id
        item_id = next_id + 1
        objects[outlines_id] = (
            f"<< /Type /Outlines /Count 1 /First {item_id} 0 R /Last {item_id} 0 R >>"
        ).encode("ascii")
        objects[item_id] = (
            f"<< /Title (First Page) /Parent {outlines_id} 0 R "
            f"/Dest [{page_obj_ids[0]} 0 R /XYZ 0 792 null] >>"
        ).encode("ascii")
        catalog += f" /Outlines {outlines_id} 0 R".encode("ascii")
        next_id += 2
    if widget_ids:
        text_id, check_id, choice_id = widget_ids
        off_id, yes_id = next_id, next_id + 1
        off_stream = b""
        yes_stream = b"0 0 20 20 re S\n2 2 16 16 re f\n"
        objects[off_id] = (
            f"<< /Type /XObject /Subtype /Form /BBox [0 0 20 20] /Length {len(off_stream)} >>\nstream\n".encode("ascii")
            + off_stream
            + b"endstream"
        )
        objects[yes_id] = (
            f"<< /Type /XObject /Subtype /Form /BBox [0 0 20 20] /Length {len(yes_stream)} >>\nstream\n".encode("ascii")
            + yes_stream
            + b"endstream"
        )
        objects[text_id] = (
            b"<< /Type /Annot /Subtype /Widget /FT /Tx /T (field1) "
            b"/Rect [100 600 300 630] /V (HELLO) /DA (/Helv 12 Tf 0 g) >>"
        )
        objects[check_id] = (
            f"<< /Type /Annot /Subtype /Widget /FT /Btn /T (checkbox1) "
            f"/Rect [100 550 120 570] /V /Off /AS /Off "
            f"/AP << /N << /Off {off_id} 0 R /Yes {yes_id} 0 R >> >> >>"
        ).encode("ascii")
        objects[choice_id] = (
            b"<< /Type /Annot /Subtype /Widget /FT /Ch /T (choice1) "
            b"/Opt [(Option A) (Option B)] /V (Option A) "
            b"/Rect [100 500 300 530] /DA (/Helv 12 Tf 0 g) >>"
        )
        fields = " ".join(f"{wid} 0 R" for wid in widget_ids)
        catalog += (
            f" /AcroForm << /Fields [{fields}] /DA (/Helv 12 Tf 0 g) "
            f"/DR << /Font << /Helv 4 0 R >> >> >>"
        ).encode("ascii")
    objects[1] = catalog + b" >>"

    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: dict[int, int] = {}
    for obj_id in sorted(objects):
        offsets[obj_id] = len(buf)
        buf.extend(f"{obj_id} 0 obj\n".encode("ascii"))
        buf.extend(objects[obj_id])
        buf.extend(b"\nendobj\n")

    xref_offset = len(buf)
    max_id = max(objects)
    buf.extend(f"xref\n0 {max_id + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for obj_id in range(1, max_id + 1):
        if obj_id in offsets:
            buf.extend(f"{offsets[obj_id]:010d} 00000 n \n".encode("ascii"))
        else:
            buf.extend(b"0000000000 65535 f \n")
    buf.extend(
        f"trailer\n<< /Size {max_id + 1} /Root 1 0 R /Info 3 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    out.write_bytes(bytes(buf))
    return out
