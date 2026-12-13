"""Document validation and text/image extraction using PyMuPDF and Pillow."""

from __future__ import annotations

import base64
import io
import os
from dataclasses import dataclass, field
from typing import Optional

import pymupdf
from PIL import Image, ImageOps, UnidentifiedImageError

from services.document_store import ExtractedLine, ExtractedPage

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
}

PDF_MAGIC = b"%PDF-"
JPEG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

MIN_DIGITAL_PDF_CHARS = 40


class DocumentValidationError(Exception):
    """Raised when an uploaded file or text fails validation."""


@dataclass
class ImagePagePayload:
    """Validated image bytes ready for multimodal transcription and preview."""

    page_number: int
    image_bytes: bytes
    mime_type: str
    preview_data_url: str


@dataclass
class ParsedDocument:
    """Result of validating and extracting a document before AI analysis."""

    filename: str
    file_type: str
    size_bytes: int
    page_count: int
    pages: list[ExtractedPage] = field(default_factory=list)
    formatted_text: str = ""
    needs_ocr: bool = False
    image_payloads: list[ImagePagePayload] = field(default_factory=list)
    extraction_warnings: list[str] = field(default_factory=list)


def format_pages_for_prompt(pages: list[ExtractedPage]) -> str:
    """Format pages with stable [P{page}-L{line}] identifiers for the LLM."""
    chunks: list[str] = []
    for page in pages:
        chunks.append(f"--- PAGE {page.page_number} ---")
        for line in page.lines:
            chunks.append(f"[{line.line_id}] {line.text}")
    return "\n".join(chunks)


def build_lines_for_page(page_number: int, raw_text: str) -> list[ExtractedLine]:
    """Split raw page text into non-empty lines with stable IDs like P1-L001."""
    lines: list[ExtractedLine] = []
    line_idx = 1
    for raw_line in raw_text.splitlines():
        cleaned = raw_line.strip()
        if not cleaned:
            continue
        line_id = f"P{page_number}-L{line_idx:03d}"
        lines.append(ExtractedLine(line_id=line_id, text=cleaned))
        line_idx += 1
    return lines


def _detect_signature(data: bytes) -> Optional[str]:
    """Identify file type from magic bytes."""
    if data.startswith(PDF_MAGIC):
        return "pdf"
    if data.startswith(JPEG_MAGIC):
        return "jpeg"
    if data.startswith(PNG_MAGIC):
        return "png"
    return None


def _validate_single_file(
    filename: str,
    mime_type: str,
    data: bytes,
) -> str:
    """Validate extension, MIME type, non-empty content, and magic bytes."""
    if not filename:
        raise DocumentValidationError("File name is missing.")
    ext = os.path.splitext(filename.lower())[1]
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError(
            f"Unsupported file extension '{ext}'. Please upload a PDF, JPG, JPEG, or PNG file."
        )
    if mime_type and mime_type.lower() not in ALLOWED_MIME_TYPES and mime_type != "application/octet-stream":
        raise DocumentValidationError(
            f"Unsupported file type '{mime_type}'. Please upload a PDF, JPG, JPEG, or PNG file."
        )
    if not data:
        raise DocumentValidationError(f"The file '{filename}' is empty.")

    sig = _detect_signature(data)
    if ext == ".pdf" and sig != "pdf":
        raise DocumentValidationError(
            f"The file '{filename}' does not have a valid PDF signature."
        )
    if ext in {".jpg", ".jpeg"} and sig != "jpeg":
        raise DocumentValidationError(
            f"The file '{filename}' does not have a valid JPEG signature."
        )
    if ext == ".png" and sig != "png":
        raise DocumentValidationError(
            f"The file '{filename}' does not have a valid PNG signature."
        )
    return sig


def _render_pixmap_to_data_url(pix: pymupdf.Pixmap) -> str:
    png_bytes = pix.tobytes("png")
    b64 = base64.b64encode(png_bytes).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _process_pdf(
    filename: str,
    data: bytes,
    max_pdf_pages: int,
) -> ParsedDocument:
    """Extract text or page images from a PDF using PyMuPDF."""
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise DocumentValidationError(
            f"Could not read '{filename}'. The PDF appears to be corrupted or invalid."
        ) from exc

    try:
        if doc.is_encrypted or doc.needs_pass:
            raise DocumentValidationError(
                f"'{filename}' is password-protected or encrypted. Please upload an unlocked PDF."
            )

        page_count = doc.page_count
        if page_count == 0:
            raise DocumentValidationError(f"'{filename}' contains no pages.")
        if page_count > max_pdf_pages:
            raise DocumentValidationError(
                f"'{filename}' has {page_count} pages, which exceeds the limit of {max_pdf_pages} pages."
            )

        pages: list[ExtractedPage] = []
        total_non_ws_chars = 0

        for idx in range(page_count):
            page = doc.load_page(idx)
            page_num = idx + 1
            text = page.get_text("text") or ""
            total_non_ws_chars += len("".join(text.split()))
            lines = build_lines_for_page(page_num, text)

            # Render preview thumbnail (1.2x scale for crisp readability)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2), alpha=False)
            preview_url = _render_pixmap_to_data_url(pix)
            pages.append(
                ExtractedPage(
                    page_number=page_num,
                    lines=lines,
                    preview_data_url=preview_url,
                )
            )

        if total_non_ws_chars >= MIN_DIGITAL_PDF_CHARS:
            formatted = format_pages_for_prompt(pages)
            return ParsedDocument(
                filename=filename,
                file_type="application/pdf",
                size_bytes=len(data),
                page_count=page_count,
                pages=pages,
                formatted_text=formatted,
                needs_ocr=False,
            )

        # Scanned PDF: render pages at 1.8x scale for Gemini multimodal transcription
        image_payloads: list[ImagePagePayload] = []
        for idx in range(page_count):
            page = doc.load_page(idx)
            page_num = idx + 1
            pix = page.get_pixmap(matrix=pymupdf.Matrix(1.8, 1.8), alpha=False)
            png_bytes = pix.tobytes("png")
            preview_url = pages[idx].preview_data_url or _render_pixmap_to_data_url(pix)
            image_payloads.append(
                ImagePagePayload(
                    page_number=page_num,
                    image_bytes=png_bytes,
                    mime_type="image/png",
                    preview_data_url=preview_url,
                )
            )

        return ParsedDocument(
            filename=filename,
            file_type="application/pdf",
            size_bytes=len(data),
            page_count=page_count,
            pages=pages,
            needs_ocr=True,
            image_payloads=image_payloads,
            extraction_warnings=[
                "This PDF appears to be scanned or image-based. Text was transcribed by AI from page images."
            ],
        )
    finally:
        doc.close()


def _process_images(
    files: list[tuple[str, str, bytes]],
    max_image_files: int,
) -> ParsedDocument:
    """Validate and preprocess one or more uploaded page photographs."""
    if len(files) > max_image_files:
        raise DocumentValidationError(
            f"You uploaded {len(files)} images, which exceeds the limit of {max_image_files} pages per upload."
        )

    total_size = 0
    image_payloads: list[ImagePagePayload] = []
    pages: list[ExtractedPage] = []

    for idx, (filename, mime_type, data) in enumerate(files):
        total_size += len(data)
        sig = _validate_single_file(filename, mime_type, data)
        if sig not in {"jpeg", "png"}:
            raise DocumentValidationError(
                "Please do not mix PDFs and images in the same upload."
            )

        try:
            with Image.open(io.BytesIO(data)) as img:
                img.verify()
            with Image.open(io.BytesIO(data)) as img:
                img = ImageOps.exif_transpose(img)
                if img.width <= 0 or img.height <= 0:
                    raise DocumentValidationError(f"Image '{filename}' has invalid dimensions.")
                # Resize very large photos to max 2048px on longest edge to keep payload lean
                max_dim = 2048
                if max(img.width, img.height) > max_dim:
                    img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                if img.mode not in ("RGB", "L"):
                    img = img.convert("RGB")
                out_buf = io.BytesIO()
                img.save(out_buf, format="JPEG", quality=88)
                processed_bytes = out_buf.getvalue()
        except (UnidentifiedImageError, OSError) as exc:
            raise DocumentValidationError(
                f"Could not read image '{filename}'. The file may be corrupted."
            ) from exc

        b64 = base64.b64encode(processed_bytes).decode("ascii")
        preview_url = f"data:image/jpeg;base64,{b64}"
        page_num = idx + 1
        image_payloads.append(
            ImagePagePayload(
                page_number=page_num,
                image_bytes=processed_bytes,
                mime_type="image/jpeg",
                preview_data_url=preview_url,
            )
        )
        pages.append(
            ExtractedPage(
                page_number=page_num,
                lines=[],
                preview_data_url=preview_url,
            )
        )

    display_name = files[0][0] if len(files) == 1 else f"{files[0][0]} (+{len(files) - 1} pages)"
    return ParsedDocument(
        filename=display_name,
        file_type="image/jpeg",
        size_bytes=total_size,
        page_count=len(files),
        pages=pages,
        needs_ocr=True,
        image_payloads=image_payloads,
        extraction_warnings=[
            "Text was transcribed by AI from uploaded page photographs."
        ],
    )


def parse_uploaded_files(
    files: list[tuple[str, str, bytes]],
    max_total_bytes: int,
    max_pdf_pages: int = 30,
    max_image_files: int = 15,
) -> ParsedDocument:
    """Validate and parse uploaded PDF or image files."""
    if not files:
        raise DocumentValidationError("No files were uploaded.")

    total_bytes = sum(len(item[2]) for item in files)
    if total_bytes > max_total_bytes:
        max_mb = max_total_bytes / (1024 * 1024)
        raise DocumentValidationError(
            f"Total upload size exceeds the {max_mb:.0f} MB limit."
        )

    first_name, first_mime, first_data = files[0]
    first_sig = _validate_single_file(first_name, first_mime, first_data)

    if first_sig == "pdf":
        if len(files) > 1:
            raise DocumentValidationError(
                "Please upload one PDF file at a time, or upload multiple JPG/PNG page photos."
            )
        return _process_pdf(first_name, first_data, max_pdf_pages=max_pdf_pages)

    return _process_images(files, max_image_files=max_image_files)


def parse_pasted_text(text: str, max_chars: int = 150000) -> ParsedDocument:
    """Validate and parse pasted document text into page 1 with line IDs."""
    cleaned = (text or "").strip()
    if len(cleaned) < 20:
        raise DocumentValidationError(
            "Please paste at least 20 characters of document text."
        )
    if len(cleaned) > max_chars:
        raise DocumentValidationError(
            f"Pasted text exceeds the maximum length of {max_chars:,} characters."
        )

    lines = build_lines_for_page(1, cleaned)
    if not lines:
        raise DocumentValidationError("Pasted text contains no readable lines.")

    pages = [ExtractedPage(page_number=1, lines=lines, preview_data_url=None)]
    formatted = format_pages_for_prompt(pages)
    return ParsedDocument(
        filename="pasted_document.txt",
        file_type="text/plain",
        size_bytes=len(cleaned.encode("utf-8")),
        page_count=1,
        pages=pages,
        formatted_text=formatted,
        needs_ocr=False,
    )
