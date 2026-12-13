"""Tests for independent Python source-quotation verification."""

from schemas.analysis import (
    AnalysisModelOutput,
    ChatCitationOutput,
    ChatModelOutput,
    KeyFactOutput,
)
from services.document_store import ExtractedLine, ExtractedPage
from services.source_verifier import (
    verify_analysis_output,
    verify_chat_output,
    verify_citation,
)


def _sample_pages() -> list[ExtractedPage]:
    return [
        ExtractedPage(
            page_number=1,
            lines=[
                ExtractedLine("P1-L001", "RESIDENTIAL RENTAL AGREEMENT"),
                ExtractedLine("P1-L002", "Monthly rent is Rs. 12,000/- payable on the 5th day."),
                ExtractedLine("P1-L003", "Security deposit is Rs. 36,000/- interest-free."),
            ],
        )
    ]


def test_verify_valid_citation_and_whitespace_normalization():
    pages = _sample_pages()
    ok, note = verify_citation(
        pages=pages,
        page_num=1,
        line_ids=["P1-L002"],
        quote="Monthly rent is   Rs. 12,000/- payable on the 5th day.",
    )
    assert ok is True
    assert note is None


def test_reject_invented_quotation():
    pages = _sample_pages()
    ok, note = verify_citation(
        pages=pages,
        page_num=1,
        line_ids=["P1-L002"],
        quote="Monthly rent is Rs. 50,000/- with free parking.",
    )
    assert ok is False
    assert "does not match" in (note or "")


def test_reject_missing_page_or_line_id():
    pages = _sample_pages()
    ok_page, _ = verify_citation(pages, 9, ["P9-L001"], "anything")
    ok_line, _ = verify_citation(pages, 1, ["P1-L999"], "Monthly rent")
    assert ok_page is False
    assert ok_line is False


def test_verify_analysis_output_marks_verified_and_unverified():
    pages = _sample_pages()
    raw = AnalysisModelOutput(
        document_type="Rental Agreement",
        language="en",
        summary="A residential rental agreement.",
        key_facts=[
            KeyFactOutput(
                category="amounts_payments",
                label="Monthly Rent",
                original_value="Rs. 12,000/-",
                explanation="You pay 12,000 every month.",
                page=1,
                line_ids=["P1-L002"],
                quote="Monthly rent is Rs. 12,000/- payable on the 5th day.",
            ),
            KeyFactOutput(
                category="amounts_payments",
                label="Invented Fee",
                original_value="Rs. 5,000",
                explanation="Fabricated claim.",
                page=1,
                line_ids=["P1-L002"],
                quote="Fabricated quote not in document",
            ),
        ],
        disclaimer="Disclaimer text",
    )
    result = verify_analysis_output(raw, pages)
    assert result.key_facts[0].verified is True
    assert result.key_facts[1].verified is False


def test_verify_chat_output_rejects_hallucinated_citation():
    pages = _sample_pages()
    raw = ChatModelOutput(
        answer="The deposit is Rs. 36,000.",
        found_in_document=True,
        citations=[
            ChatCitationOutput(
                page=1,
                line_ids=["P1-L003"],
                quote="Nonexistent quote",
            )
        ],
    )
    result = verify_chat_output(raw, pages)
    assert result.citations[0].verified is False
