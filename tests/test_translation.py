"""Tests for consolidated multilingual translation, caching, completeness, and latency."""

import time

from app import create_app
from prompts.analysis import DISCLAIMERS
from schemas.analysis import (
    AnalysisModelOutput,
    ChecklistItemOutput,
    ConcernItemOutput,
    KeyFactOutput,
)


class CountingMockGemini:
    is_configured = True
    model_name = "gemini-3.8-flash"

    def __init__(self, fail_translation: bool = False, incomplete_first: bool = False):
        self.analyze_calls = 0
        self.translate_calls = 0
        self.fail_translation = fail_translation
        self.incomplete_first = incomplete_first

    def analyze_document(self, document_text: str, language: str, simple_mode: bool = False):
        self.analyze_calls += 1
        return AnalysisModelOutput(
            document_type="Rental Agreement",
            language=language,
            summary="Monthly rent is Rs. 12,000 due on the 5th day of each month.",
            key_facts=[
                KeyFactOutput(
                    category="amounts_payments",
                    label="Monthly Rent",
                    original_value="Rs. 12,000/-",
                    explanation="You must pay Rs. 12,000 every month.",
                    page=1,
                    line_ids=["P1-L013"],
                    quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                )
            ],
            checklist=[
                ChecklistItemOutput(
                    action="Pay monthly rent",
                    description="Pay Rs. 12,000 by the 5th of each month.",
                    deadline="5th day of each month",
                    action_type="required",
                    page=1,
                    line_ids=["P1-L014"],
                    quote="(Rupees Twelve Thousand only) on or before the 5th day of each calendar month.",
                )
            ],
            concerns=[
                ConcernItemOutput(
                    title="Deposit forfeiture",
                    category="potential_concern",
                    reason="Leaving before 6 months forfeits the entire deposit.",
                    possible_consequence="You could lose Rs. 36,000.",
                    question_to_ask="Can this be pro-rated?",
                    page=2,
                    line_ids=["P2-L009", "P2-L010"],
                    quote="8. EARLY EXIT & DEPOSIT FORFEITURE: If the Tenant vacates the premises before completing 6 months of stay, the entire security deposit of Rs. 36,000/-",
                )
            ],
            suggested_questions=["When is the monthly rent due?"],
            deadlines_to_highlight=["5th day of each month"],
            disclaimer=DISCLAIMERS[language],
        )

    def translate_analysis(
        self,
        source_analysis: dict,
        target_language: str,
        simple_mode: bool = False,
        correction_note: str | None = None,
    ):
        self.translate_calls += 1
        if self.fail_translation:
            from services.gemini_service import GeminiServiceError

            raise GeminiServiceError("Temporary translation error", status_code=503)

        if self.incomplete_first and self.translate_calls == 1 and target_language == "hi":
            # Simulate partial untranslated English summary on first attempt
            return AnalysisModelOutput(
                document_type="किराया अनुबंध",
                language="hi",
                summary="This summary was accidentally left in English by the model.",
                key_facts=[
                    KeyFactOutput(
                        category="amounts_payments",
                        label="मासिक किराया",
                        original_value="Rs. 12,000/-",
                        explanation="आपको हर महीने ₹12,000 देने होंगे।",
                        page=1,
                        line_ids=["P1-L013"],
                        quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                    )
                ],
                checklist=[],
                concerns=[],
                suggested_questions=["किराया कब देना है?"],
                disclaimer=DISCLAIMERS["hi"],
            )

        if target_language == "hi":
            return AnalysisModelOutput(
                document_type="किराया अनुबंध",
                language="hi",
                summary="मासिक किराया ₹12,000 है जो हर महीने की 5 तारीख तक देना होगा।",
                key_facts=[
                    KeyFactOutput(
                        category="amounts_payments",
                        label="मासिक किराया",
                        original_value="Rs. 12,000/-",
                        explanation="आपको हर महीने ₹12,000 देने होंगे।",
                        page=1,
                        line_ids=["P1-L013"],
                        quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                    )
                ],
                checklist=[
                    ChecklistItemOutput(
                        action="मासिक किराया चुकाएँ",
                        description="हर महीने की 5 तारीख तक ₹12,000 का भुगतान करें।",
                        deadline="हर महीने की 5 तारीख",
                        action_type="required",
                        page=1,
                        line_ids=["P1-L014"],
                        quote="(Rupees Twelve Thousand only) on or before the 5th day of each calendar month.",
                    )
                ],
                concerns=[
                    ConcernItemOutput(
                        title="जमा राशि जब्त होना",
                        category="potential_concern",
                        reason="6 महीने से पहले छोड़ने पर पूरी जमा राशि जब्त हो जाएगी।",
                        possible_consequence="आपको ₹36,000 का नुकसान हो सकता है।",
                        question_to_ask="क्या इसमें आनुपातिक कटौती हो सकती है?",
                        page=2,
                        line_ids=["P2-L009", "P2-L010"],
                        quote="8. EARLY EXIT & DEPOSIT FORFEITURE: If the Tenant vacates the premises before completing 6 months of stay, the entire security deposit of Rs. 36,000/-",
                    )
                ],
                suggested_questions=["मासिक किराया कब देना है?"],
                deadlines_to_highlight=["हर महीने की 5 तारीख"],
                disclaimer=DISCLAIMERS["hi"],
            )

        return AnalysisModelOutput(
            document_type="ભાડા કરાર",
            language="gu",
            summary="માસિક ભાડું ₹12,000 છે જે દર મહિનાની 5 તારીખ સુધીમાં ચૂકવવાનું રહેશે.",
            key_facts=[
                KeyFactOutput(
                    category="amounts_payments",
                    label="માસિક ભાડું",
                    original_value="Rs. 12,000/-",
                    explanation="તમારે દર મહિને ₹12,000 ચૂકવવા પડશે.",
                    page=1,
                    line_ids=["P1-L013"],
                    quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                )
            ],
            checklist=[
                ChecklistItemOutput(
                    action="માસિક ભાડું ચૂકવો",
                    description="દર મહિનાની 5 તારીખ સુધીમાં ₹12,000 ચૂકવો.",
                    deadline="દર મહિનાની 5 તારીખ",
                    action_type="required",
                    page=1,
                    line_ids=["P1-L014"],
                    quote="(Rupees Twelve Thousand only) on or before the 5th day of each calendar month.",
                )
            ],
            concerns=[
                ConcernItemOutput(
                    title="ડિપોઝિટ જપ્ત થવી",
                    category="potential_concern",
                    reason="6 મહિના પહેલાં ખાલી કરવા પર સંપૂર્ણ ડિપોઝિટ જપ્ત થશે.",
                    possible_consequence="તમને ₹36,000 નું નુકસાન થઈ શકે છે.",
                    question_to_ask="શું તેમાં પ્રમાણસર કપાત થઈ શકે?",
                    page=2,
                    line_ids=["P2-L009", "P2-L010"],
                    quote="8. EARLY EXIT & DEPOSIT FORFEITURE: If the Tenant vacates the premises before completing 6 months of stay, the entire security deposit of Rs. 36,000/-",
                )
            ],
            suggested_questions=["માસિક ભાડું ક્યારે ચૂકવવાનું છે?"],
            deadlines_to_highlight=["દર મહિનાની 5 તારીખ"],
            disclaimer=DISCLAIMERS["gu"],
        )


def test_consolidated_translation_caching_and_latency():
    gemini = CountingMockGemini()
    app = create_app({"TESTING": True}, gemini_service=gemini)
    client = app.test_client()

    # Initial analysis in English
    r_init = client.post("/api/analyze", data={"use_sample": "true", "language": "en"})
    assert r_init.status_code == 200
    doc_id = r_init.get_json()["document"]["document_id"]
    assert gemini.analyze_calls == 1
    assert gemini.translate_calls == 0

    # Switch to Gujarati -> 1 consolidated translation call, no re-analysis
    r_gu = client.post("/api/translate", json={"document_id": doc_id, "language": "gu"})
    assert r_gu.status_code == 200
    gu_data = r_gu.get_json()
    assert gu_data["cached"] is False
    assert gu_data["analysis"]["key_facts"][0]["verified"] is True
    assert gu_data["analysis"]["checklist"][0]["id"] == "task-1"
    assert gemini.analyze_calls == 1
    assert gemini.translate_calls == 1

    # Switch to Hindi -> 1 consolidated translation call
    r_hi = client.post("/api/translate", json={"document_id": doc_id, "language": "hi"})
    assert r_hi.status_code == 200
    assert r_hi.get_json()["cached"] is False
    assert gemini.translate_calls == 2

    # Switch back to Gujarati & English -> 0 Gemini calls, < 200ms cached latency
    t0 = time.perf_counter()
    r_gu_cached = client.post("/api/translate", json={"document_id": doc_id, "language": "gu"})
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert r_gu_cached.status_code == 200
    assert r_gu_cached.get_json()["cached"] is True
    assert elapsed_ms < 200
    assert gemini.translate_calls == 2
    assert gemini.analyze_calls == 1

    # Delete document -> clears all cached translations
    assert client.delete(f"/api/document/{doc_id}").status_code == 200
    assert client.post("/api/translate", json={"document_id": doc_id, "language": "hi"}).status_code == 404


def test_incomplete_translation_triggers_targeted_correction():
    gemini = CountingMockGemini(incomplete_first=True)
    app = create_app({"TESTING": True}, gemini_service=gemini)
    client = app.test_client()

    r_init = client.post("/api/analyze", data={"use_sample": "true", "language": "en"})
    doc_id = r_init.get_json()["document"]["document_id"]

    r_hi = client.post("/api/translate", json={"document_id": doc_id, "language": "hi"})
    assert r_hi.status_code == 200
    assert gemini.translate_calls == 2  # 1 initial + 1 targeted correction
    assert "मासिक किराया" in r_hi.get_json()["analysis"]["summary"]


def test_translation_failure_preserves_session_for_retry():
    gemini = CountingMockGemini(fail_translation=True)
    app = create_app({"TESTING": True}, gemini_service=gemini)
    client = app.test_client()

    r_init = client.post("/api/analyze", data={"use_sample": "true", "language": "en"})
    doc_id = r_init.get_json()["document"]["document_id"]

    r_fail = client.post("/api/translate", json={"document_id": doc_id, "language": "gu"})
    assert r_fail.status_code == 503

    # Retry succeeds once service recovers
    gemini.fail_translation = False
    r_retry = client.post("/api/translate", json={"document_id": doc_id, "language": "gu"})
    assert r_retry.status_code == 200
    assert r_retry.get_json()["analysis"]["language"] == "gu"
