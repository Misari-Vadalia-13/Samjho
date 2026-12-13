"""Tests for document validation, PDF extraction, and image preprocessing."""

import io
import os
import pymupdf
import pytest
from PIL import Image

from services.document_parser import (
    DocumentValidationError,
    parse_pasted_text,
    parse_uploaded_files,
)

SAMPLES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "samples")


def test_parse_two_page_digital_sample_pdf():
    pdf_path = os.path.join(SAMPLES_DIR, "sample_rental_agreement.pdf")
    with open(pdf_path, "rb") as f:
        data = f.read()

    parsed = parse_uploaded_files(
        files=[("sample_rental_agreement.pdf", "application/pdf", data)],
        max_total_bytes=10 * 1024 * 1024,
        max_pdf_pages=30,
    )
    assert parsed.page_count == 2
    assert parsed.needs_ocr is False
    assert "P1-L001" in parsed.formatted_text
    assert "P2-L001" in parsed.formatted_text
    assert "12,000" in parsed.formatted_text
    assert "36,000" in parsed.formatted_text


def test_parse_photographed_jpg_pages():
    img1_path = os.path.join(SAMPLES_DIR, "sample_rental_v1_page_1.jpg")
    img2_path = os.path.join(SAMPLES_DIR, "sample_rental_v1_page_2.jpg")
    with open(img1_path, "rb") as f1, open(img2_path, "rb") as f2:
        d1, d2 = f1.read(), f2.read()

    parsed = parse_uploaded_files(
        files=[
            ("page1.jpg", "image/jpeg", d1),
            ("page2.jpg", "image/jpeg", d2),
        ],
        max_total_bytes=10 * 1024 * 1024,
    )
    assert parsed.page_count == 2
    assert parsed.needs_ocr is True
    assert len(parsed.image_payloads) == 2
    assert parsed.image_payloads[0].mime_type == "image/jpeg"


def test_parse_scanned_pdf_triggers_ocr():
    # Create a 1-page PDF containing only an image (no extractable text)
    img = Image.new("RGB", (200, 200), color="white")
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")

    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(pymupdf.Rect(10, 10, 190, 190), stream=img_buf.getvalue())
    pdf_bytes = doc.tobytes()
    doc.close()

    parsed = parse_uploaded_files(
        files=[("scanned.pdf", "application/pdf", pdf_bytes)],
        max_total_bytes=10 * 1024 * 1024,
    )
    assert parsed.needs_ocr is True
    assert len(parsed.image_payloads) == 1


def test_reject_unsupported_file_type():
    with pytest.raises(DocumentValidationError, match="Unsupported file extension"):
        parse_uploaded_files(
            files=[("malware.exe", "application/octet-stream", b"MZ12345")],
            max_total_bytes=10 * 1024 * 1024,
        )


def test_reject_fake_pdf_signature():
    with pytest.raises(DocumentValidationError, match="valid PDF signature"):
        parse_uploaded_files(
            files=[("fake.pdf", "application/pdf", b"Not a real PDF")],
            max_total_bytes=10 * 1024 * 1024,
        )


def test_reject_oversized_file():
    with pytest.raises(DocumentValidationError, match="exceeds"):
        parse_uploaded_files(
            files=[("big.pdf", "application/pdf", b"%PDF-" + b"0" * 2048)],
            max_total_bytes=1024,
        )


def test_reject_corrupted_pdf():
    with pytest.raises(DocumentValidationError, match="corrupted"):
        parse_uploaded_files(
            files=[("broken.pdf", "application/pdf", b"%PDF-1.4\n%%corrupted-bytes")],
            max_total_bytes=10 * 1024 * 1024,
        )


def test_reject_encrypted_pdf():
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Secret rental agreement")
    enc_bytes = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="secret123",
        owner_pw="owner123",
    )
    doc.close()

    with pytest.raises(DocumentValidationError, match="encrypted"):
        parse_uploaded_files(
            files=[("locked.pdf", "application/pdf", enc_bytes)],
            max_total_bytes=10 * 1024 * 1024,
        )


def test_reject_pdf_exceeding_page_limit():
    doc = pymupdf.open()
    for i in range(5):
        p = doc.new_page()
        p.insert_text((50, 50), f"Page {i + 1} content for testing.")
    pdf_bytes = doc.tobytes()
    doc.close()

    with pytest.raises(DocumentValidationError, match="exceeds the limit of 3 pages"):
        parse_uploaded_files(
            files=[("five_pages.pdf", "application/pdf", pdf_bytes)],
            max_total_bytes=10 * 1024 * 1024,
            max_pdf_pages=3,
        )


def test_parse_pasted_text():
    parsed = parse_pasted_text("Monthly rent is Rs. 12,000 payable on the 5th day of every month.")
    assert parsed.page_count == 1
    assert "P1-L001" in parsed.formatted_text


def test_reject_empty_file_and_mixed_pdf_image():
    with pytest.raises(DocumentValidationError, match="empty"):
        parse_uploaded_files(
            files=[("empty.pdf", "application/pdf", b"")],
            max_total_bytes=10 * 1024 * 1024,
        )

    with pytest.raises(DocumentValidationError, match="one PDF file at a time"):
        parse_uploaded_files(
            files=[
                ("a.pdf", "application/pdf", b"%PDF-1.4"),
                ("b.jpg", "image/jpeg", b"\xff\xd8\xff"),
            ],
            max_total_bytes=10 * 1024 * 1024,
        )
