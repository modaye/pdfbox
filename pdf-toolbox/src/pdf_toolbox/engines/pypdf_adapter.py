"""pypdf adapter for inspection and lossless page-structure operations.

Engine-specific objects (PdfReader, PdfWriter) never leave this module.
Output verification uses pypdfium2, an independent parser/renderer.
"""
from __future__ import annotations

import importlib.metadata
from pathlib import Path
from typing import Any, Mapping

import pypdf
import pypdfium2 as pdfium

from pdf_toolbox.domain.documents import DocumentProfile, Evidence
from pdf_toolbox.domain.errors import ErrorCode, ToolError
from pdf_toolbox.engines.contracts import (
    EngineCapabilities,
    ExecutionPlan,
    ProbeRequest,
)
from pdf_toolbox.execution.context import TaskContext

try:
    PYPDF_VERSION = importlib.metadata.version("pypdf")
except importlib.metadata.PackageNotFoundError:
    PYPDF_VERSION = "unknown"

OPERATIONS = frozenset(
    {
        "inspect", "split_pages", "select_pages", "merge_documents", "rotate_pages",
        "extract_text", "compress_lossless", "validate_structure",
        "encrypt", "decrypt", "fill_form", "flatten_form",
    }
)
PERMISSION_MAP = {
    "print": "PRINT",
    "modify": "MODIFY",
    "extract": "EXTRACT",
    "annotate": "ADD_OR_MODIFY",
    "fill_forms": "FILL_FORM_FIELDS",
    "accessibility": "EXTRACT_TEXT_AND_GRAPHICS",
    "assemble": "ASSEMBLE_DOC",
    "print_high_res": "PRINT_TO_REPRESENTATION",
}


class PypdfAdapter:
    engine_id = "pypdf"
    engine_version = PYPDF_VERSION

    def get_capabilities(self) -> EngineCapabilities:
        return EngineCapabilities(
            engine_id=self.engine_id,
            engine_version=self.engine_version,
            operations=OPERATIONS,
            platforms=frozenset({"Windows", "Linux", "Darwin"}),
            preservation={
                "bookmarks": "best_effort",
                "forms": "best_effort",
                "signatures": "invalidated",
                "attachments": "best_effort",
                "metadata": "best_effort",
                "page_content": "guaranteed",
            },
            license_policy_id="TierA-BSD-3-Clause",
        )

    def probe(self, request: ProbeRequest) -> DocumentProfile:
        try:
            reader = pypdf.PdfReader(request.path, strict=False)
        except pypdf.errors.PdfReadError as exc:
            raise ToolError(ErrorCode.PDF_PARSE_FAILED, "unable to parse PDF structure") from exc

        encrypted = bool(reader.is_encrypted)
        page_count = len(reader.pages) if not encrypted else None
        has_text: Evidence = None
        has_images: Evidence = None
        if not encrypted and page_count:
            texts = []
            images: Evidence = False
            for page in reader.pages[: min(page_count, 5)]:
                texts.append(page.extract_text() or "")
                try:
                    images = bool(images) or bool(page.images)
                except Exception:
                    images = None
            has_text = any(t.strip() for t in texts) if all(isinstance(t, str) for t in texts) else None
            has_images = images

        has_bookmarks: Evidence = bool(reader.outline) if not encrypted else None
        has_forms: Evidence = None
        has_attachments: Evidence = None
        has_signatures: Evidence = None
        try:
            root = reader.trailer["/Root"]
            acro = root.get("/AcroForm")
            if acro:
                has_forms = True
                has_signatures = None
        except Exception:
            pass

        return DocumentProfile(
            fingerprint=request.fingerprint,
            pdf_version=reader.pdf_header,
            page_count=page_count,
            encrypted=encrypted,
            password_required=encrypted,
            has_text=has_text,
            has_images=has_images,
            has_forms=has_forms,
            has_signatures=has_signatures,
            has_bookmarks=has_bookmarks,
            has_attachments=has_attachments,
            probe_engine=self.engine_id,
            probe_engine_version=self.engine_version,
        )

    @staticmethod
    def _open(path: str) -> pypdf.PdfReader:
        try:
            reader = pypdf.PdfReader(path, strict=False)
        except pypdf.errors.PdfReadError as exc:
            raise ToolError(ErrorCode.PDF_PARSE_FAILED, "unable to parse PDF structure") from exc
        if reader.is_encrypted:
            raise ToolError(
                ErrorCode.PDF_ENCRYPTED_PASSWORD_REQUIRED,
                "encrypted PDF requires an authorized password reference",
            )
        return reader

    @staticmethod
    def _add_pages(writer: pypdf.PdfWriter, reader: pypdf.PdfReader, pages: list[int]) -> None:
        for page_no in pages:
            writer.add_page(reader.pages[page_no - 1])

    @staticmethod
    def _copy_metadata(writer: pypdf.PdfWriter, reader: pypdf.PdfReader) -> None:
        if reader.metadata:
            writer.add_metadata(
                {str(k): str(v) for k, v in reader.metadata.items() if v is not None}
            )

    @staticmethod
    def _write_staged(writer: pypdf.PdfWriter, staging: Path, filename: str) -> dict[str, Any]:
        out_path = staging / filename
        with open(out_path, "wb") as f:
            writer.write(f)
        return {
            "staged_path": str(out_path),
            "filename": filename,
            "expected_pages": len(writer.pages),
        }

    def execute(self, plan: ExecutionPlan, context: TaskContext) -> Mapping[str, Any]:
        args = plan.normalized_arguments
        staging = Path(plan.staging_workspace)
        staging.mkdir(parents=True, exist_ok=True)
        op = plan.operation

        if op == "inspect":
            reader = self._open(args["source"]["path"])
            context.report_progress("inspect", 1, 1)
            meta = reader.metadata or {}
            return {
                "pdf_version": reader.pdf_header,
                "page_count": len(reader.pages),
                "metadata": {str(k): str(v) for k, v in meta.items() if v is not None},
                "page_sizes_pt": [
                    {"width": float(p.mediabox.width), "height": float(p.mediabox.height)}
                    for p in reader.pages
                ],
                "encrypted": bool(reader.is_encrypted),
                "bookmark_count": len(reader.outline),
            }

        if op == "split_pages":
            reader = self._open(args["source"]["path"])
            ranges: list[dict[str, int]] = args["ranges_parsed"]
            outputs: list[dict[str, Any]] = []
            for idx, r in enumerate(ranges, start=1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                writer = pypdf.PdfWriter()
                self._add_pages(writer, reader, list(range(r["start"], r["end"] + 1)))
                filename = args["name_template"].format(
                    stem=Path(args["source"]["path"]).stem,
                    index=idx,
                    start=r["start"],
                    end=r["end"],
                )
                outputs.append(self._write_staged(writer, staging, filename))
                context.report_progress("split_pages", idx, len(ranges))
            return {"staged_outputs": outputs}

        if op == "select_pages":
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, args["pages"])
            self._copy_metadata(writer, reader)
            filename = args.get("filename") or f"{Path(args['source']['path']).stem}_selected.pdf"
            context.report_progress("select_pages", len(args["pages"]), len(args["pages"]))
            return {"staged_outputs": [self._write_staged(writer, staging, filename)]}

        if op == "merge_documents":
            writer = pypdf.PdfWriter()
            inputs: list[dict[str, Any]] = args["inputs_parsed"]
            for idx, item in enumerate(inputs, start=1):
                if context.is_cancelled():
                    raise ToolError(ErrorCode.CANCELLED_BEFORE_COMMIT, "task cancelled before commit")
                reader = self._open(item["path"])
                pages: list[int] | None = item.get("pages")
                # append() imports outlines and AcroForm where pypdf supports them
                zero_based = [p - 1 for p in pages] if pages is not None else None
                writer.append(reader, pages=zero_based, import_outline=args.get("import_outline", True))
                if idx == 1:
                    self._copy_metadata(writer, reader)
                context.report_progress("merge_documents", idx, len(inputs))
            filename = args.get("filename") or "merged.pdf"
            return {"staged_outputs": [self._write_staged(writer, staging, filename)]}

        if op == "rotate_pages":
            reader = self._open(args["source"]["path"])
            writer = pypdf.PdfWriter()
            self._add_pages(writer, reader, list(range(1, len(reader.pages) + 1)))
            self._copy_metadata(writer, reader)
            angle: int = args["angle"]
            selected = set(args["pages"])
            for idx, page in enumerate(writer.pages, start=1):
                if idx in selected:
                    page.rotate(angle)
            filename = args.get("filename") or f"{Path(args['source']['path']).stem}_rotated.pdf"
            context.report_progress("rotate_pages", len(args["pages"]), len(args["pages"]))
            return {"staged_outputs": [self._write_staged(writer, staging, filename)]}

        if op == "extract_text":
            reader = self._open(args["source"]["path"])
            pages_text = [p.extract_text() or "" for p in reader.pages]
            sep = "\n\n" if args.get("join_with") == "blank_line" else "\f"
            content = sep.join(pages_text)
            filename = args.get("filename") or f"{Path(args['source']['path']).stem}.txt"
            out_path = staging / filename
            out_path.write_text(content, encoding="utf-8")
            context.report_progress("extract_text", len(pages_text), len(pages_text))
            return {
                "staged_outputs": [
                    {"staged_path": str(out_path), "filename": filename, "expected_pages": None}
                ],
                "page_count": len(pages_text),
                "text_length": len(content),
            }

        if op == "compress_lossless":
            source = args["source"]["path"]
            reader = self._open(source)
            writer = pypdf.PdfWriter(clone_from=reader)
            writer.compress_identical_objects(
                remove_duplicates=True, remove_unreferenced=True
            )
            # pypdf 6.x removed compress_content_streams; flate-encode raw streams directly.
            from pypdf.generic import ArrayObject, IndirectObject

            def _flate(obj) -> None:
                if isinstance(obj, IndirectObject):
                    obj = obj.get_object()
                if hasattr(obj, "flate_encode") and obj.get("/Filter") is None:
                    obj.flate_encode()

            for page in writer.pages:
                contents = page.get("/Contents")
                if isinstance(contents, ArrayObject):
                    for item in contents:
                        _flate(item)
                elif contents is not None:
                    _flate(contents)
            filename = args.get("filename") or f"{Path(source).stem}_optimized.pdf"
            staged = self._write_staged(writer, staging, filename)
            context.report_progress("compress_lossless", 1, 1)
            return {
                "staged_outputs": [staged],
                "input_bytes": Path(source).stat().st_size,
                "output_bytes": Path(staged["staged_path"]).stat().st_size,
            }

        if op == "validate_structure":
            source = args["source"]["path"]
            issues: list[str] = []
            strict_ok = True
            tail = Path(source).read_bytes()[-2048:].decode("latin-1")
            checks = {"strict_parse": False, "xref_present": "startxref" in tail, "trailer_has_root": False, "page_tree_walkable": False}
            pdf_version = None
            page_count = None
            try:
                reader = pypdf.PdfReader(source, strict=True)
                checks["strict_parse"] = True
                pdf_version = reader.pdf_header
                checks["trailer_has_root"] = "/Root" in str(reader.trailer)
                page_count = len(reader.pages)
                for page in reader.pages:
                    _ = page.mediabox
                checks["page_tree_walkable"] = True
            except Exception as exc:
                issues.append(f"strict_parse_failed: {type(exc).__name__}: {exc}")
            context.report_progress("validate_structure", 1, 1)
            return {
                "valid": all(checks.values()) and not issues,
                "pdf_version": pdf_version,
                "page_count": page_count,
                "checks": checks,
                "issues": issues,
            }

        if op == "encrypt":
            from pypdf.constants import UserAccessPermissions

            source = args["source"]["path"]
            reader = self._open(source)
            writer = pypdf.PdfWriter(clone_from=reader)
            flag = UserAccessPermissions(0)
            for name in args["permissions"]:
                flag |= getattr(UserAccessPermissions, PERMISSION_MAP[name])
            writer.encrypt(
                user_password=args["user_password"],
                owner_password=args.get("owner_password") or args["user_password"],
                algorithm="AES-256",
                permissions_flag=flag,
            )
            filename = args.get("filename") or f"{Path(source).stem}_encrypted.pdf"
            staged = self._write_staged(writer, staging, filename)
            context.report_progress("encrypt", 1, 1)
            return {
                "staged_outputs": [staged],
                "algorithm": "AES-256",
                "permissions": list(args["permissions"]),
            }

        if op == "decrypt":
            source = args["source"]["path"]
            reader = pypdf.PdfReader(source, strict=False)
            if not reader.is_encrypted:
                raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, "input PDF is not encrypted")
            result = reader.decrypt(args["password"])
            if not result:
                raise ToolError(
                    ErrorCode.PDF_ENCRYPTED_PASSWORD_REQUIRED,
                    "incorrect password or unsupported encryption",
                )
            writer = pypdf.PdfWriter(clone_from=reader)
            filename = args.get("filename") or f"{Path(source).stem}_decrypted.pdf"
            staged = self._write_staged(writer, staging, filename)
            context.report_progress("decrypt", 1, 1)
            return {"staged_outputs": [staged], "decrypted": True}

        if op in ("fill_form", "flatten_form"):
            from pypdf.generic import ArrayObject, NameObject

            source = args["source"]["path"]
            reader = self._open(source)
            fields = reader.get_fields() or {}
            writer = pypdf.PdfWriter(clone_from=reader)

            if op == "fill_form":
                values: dict[str, str] = args["values"]
                unknown = [k for k in values if k not in fields]
                if unknown:
                    raise ToolError(
                        ErrorCode.PDF_UNSUPPORTED_FEATURE,
                        f"unknown form fields: {', '.join(unknown)}",
                    )
            else:
                values = {
                    name: str(obj["/V"])
                    for name, obj in fields.items()
                    if obj.get("/V") is not None
                }

            def local_values(page) -> dict[str, str]:
                annots = page.get("/Annots") or []
                found = {}
                for ref in annots:
                    obj = ref.get_object()
                    if obj.get("/Subtype") == "/Widget":
                        name = str(obj.get("/T", ""))
                        if name in values:
                            found[name] = values[name]
                return found

            flattened = op == "flatten_form"
            for page in writer.pages:
                lv = local_values(page)
                if lv:
                    writer.update_page_form_field_values(
                        page, lv, auto_regenerate=True, flatten=flattened
                    )
                if flattened:
                    annots = page.get("/Annots")
                    if annots:
                        kept = ArrayObject()
                        for ref in annots:
                            if ref.get_object().get("/Subtype") != "/Widget":
                                kept.append(ref)
                        if kept:
                            page[NameObject("/Annots")] = kept
                        elif NameObject("/Annots") in page:
                            del page[NameObject("/Annots")]
            if flattened and NameObject("/AcroForm") in writer._root_object:
                del writer._root_object[NameObject("/AcroForm")]

            filename = args.get("filename") or (
                f"{Path(source).stem}_flattened.pdf" if flattened else f"{Path(source).stem}_filled.pdf"
            )
            staged = self._write_staged(writer, staging, filename)
            context.report_progress(op, 1, 1)
            return {
                "staged_outputs": [staged],
                "form_field_count": len(fields),
                "updated_fields": list(values.keys()) if not flattened else [],
                "flattened": flattened,
            }

        raise ToolError(ErrorCode.PDF_UNSUPPORTED_FEATURE, f"operation not supported: {op}")

    def verify(
        self,
        output_path: str,
        expected_pages: int | None,
        password: str | None = None,
        expect_encrypted: bool = False,
    ) -> Mapping[str, Any]:
        """Independent verification via PDFium; never trust the writing parser alone."""
        report: dict[str, Any] = {"verifier": "pypdfium2"}
        if expect_encrypted:
            if not password:
                raise ToolError(ErrorCode.OUTPUT_VALIDATION_FAILED, "missing password for encrypted verification")
            try:
                reader = pypdf.PdfReader(output_path, strict=False)
                encrypted = bool(reader.is_encrypted)
                decrypted_ok = bool(reader.decrypt(password)) if encrypted else False
                enc_dict = reader.trailer["/Encrypt"].get_object() if encrypted else {}
                algorithm = str(enc_dict.get("/Filter", "unknown"))
                # Verify that opening without a password fails
                no_password_blocked = False
                try:
                    pdfium.PdfDocument(output_path).close()
                except Exception:
                    no_password_blocked = True
            except Exception as exc:
                raise ToolError(
                    ErrorCode.OUTPUT_VALIDATION_FAILED,
                    "encrypted output verification failed",
                ) from exc
            if not (encrypted and decrypted_ok and no_password_blocked):
                raise ToolError(
                    ErrorCode.OUTPUT_VALIDATION_FAILED,
                    "encrypted output failed password protection check",
                )
            report.update(
                {
                    "encrypted": True,
                    "password_required": no_password_blocked,
                    "algorithm": algorithm,
                }
            )
        try:
            doc = pdfium.PdfDocument(output_path, password=password)
            actual_pages = len(doc)
            page_sizes = []
            for i in range(actual_pages):
                page = doc[i]
                page_sizes.append({"width": page.get_width(), "height": page.get_height()})
                page.close()
            doc.close()
        except Exception as exc:
            raise ToolError(
                ErrorCode.OUTPUT_VALIDATION_FAILED,
                "independent PDFium verification failed",
            ) from exc

        if expected_pages is not None and actual_pages != expected_pages:
            raise ToolError(
                ErrorCode.OUTPUT_VALIDATION_FAILED,
                f"expected {expected_pages} pages, PDFium found {actual_pages}",
            )
        report.update({"page_count": actual_pages, "page_sizes": page_sizes})
        return report
