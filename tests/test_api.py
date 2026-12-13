"""End-to-end Flask API tests with mocked Gemini service and bonus features."""

import io
import os
from PIL import Image

from app import create_app
from prompts.analysis import DISCLAIMERS
from prompts.document_chat import NOT_FOUND_MESSAGES
from schemas.analysis import (
    AnalysisModelOutput,
    ChatCitationOutput,
    ChatModelOutput,
    ChecklistItemOutput,
    ComparisonChangeOutput,
    ComparisonModelOutput,
    ConcernItemOutput,
    KeyFactOutput,
    TranscribedPage,
    TranscriptionModelOutput,
)
from services.gemini_service import GeminiService, GeminiServiceError, _is_daily_quota_error


class MockGeminiService:
    is_configured = True
    model_name = "gemini-3.8-flash"

    def transcribe_images(self, image_payloads):
        return TranscriptionModelOutput(
            pages=[
                TranscribedPage(
                    page=1,
                    lines=[
                        "Monthly rent is Rs. 12,000/- payable on the 5th day of each month.",
                        "Security deposit is Rs. 36,000/-.",
                    ],
                    quality_sufficient=True,
                ),
                TranscribedPage(
                    page=2,
                    lines=[
                        "Notice period is 30 days.",
                    ],
                    quality_sufficient=True,
                ),
            ]
        )

    def analyze_document(self, document_text: str, language: str, simple_mode: bool = False):
        return AnalysisModelOutput(
            document_type="Rental Agreement",
            language=language,
            summary=f"[{language}] Simple summary of the rental agreement.",
            key_facts=[
                KeyFactOutput(
                    category="amounts_payments",
                    label="Monthly Rent",
                    original_value="Rs. 12,000/-",
                    explanation="You must pay Rs. 12,000 every month.",
                    page=1,
                    line_ids=["P1-L013"],
                    quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                ),
                KeyFactOutput(
                    category="dates_deadlines",
                    label="Agreement Start Date",
                    original_value="15 January 2026",
                    explanation="The rental period begins on 15 January 2026.",
                    page=1,
                    line_ids=["P1-L012"],
                    quote="commencing on 15 January 2026 and ending on 14 December 2026.",
                ),
            ],
            checklist=[
                ChecklistItemOutput(
                    action="Pay monthly rent by 5th",
                    description="Pay Rs. 12,000 on or before the 5th of each month.",
                    deadline="15 January 2026",
                    action_type="required",
                    page=1,
                    line_ids=["P1-L014"],
                    quote="(Rupees Twelve Thousand only) on or before the 5th day of each calendar month.",
                )
            ],
            concerns=[
                ConcernItemOutput(
                    title="Full deposit forfeiture before 6 months",
                    category="potential_concern",
                    reason="Leaving before 6 months forfeits the entire Rs. 36,000 deposit.",
                    possible_consequence="You could lose Rs. 36,000 even for an emergency move.",
                    question_to_ask="Can we agree on a pro-rata deduction instead?",
                    page=2,
                    line_ids=["P2-L009", "P2-L010"],
                    quote="8. EARLY EXIT & DEPOSIT FORFEITURE: If the Tenant vacates the premises before completing 6 months of stay, the entire security deposit of Rs. 36,000/-",
                )
            ],
            missing_information=["Pet policy is not mentioned in the document."],
            suggested_questions=[
                f"[{language}] When is the monthly rent due?",
                f"[{language}] Under what conditions is the deposit forfeited?",
            ],
            deadlines_to_highlight=["15 January 2026", "5th day of each month"],
            disclaimer=DISCLAIMERS[language],
        )

    def translate_analysis(
        self,
        source_analysis: dict,
        target_language: str,
        simple_mode: bool = False,
        correction_note: str | None = None,
    ):
        if target_language == "hi":
            return AnalysisModelOutput(
                document_type="किराया अनुबंध",
                language="hi",
                summary="[hi] किराया अनुबंध का सरल सारांश।",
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
                suggested_questions=["[hi] किराया कब देना है?"],
                deadlines_to_highlight=["15 January 2026"],
                disclaimer=DISCLAIMERS["hi"],
            )
        if target_language == "gu":
            return AnalysisModelOutput(
                document_type="ભાડા કરાર",
                language="gu",
                summary="[gu] ભાડા કરારનો સરળ સારાંશ.",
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
                checklist=[],
                concerns=[],
                suggested_questions=["[gu] ભાડું ક્યારે ચૂકવવાનું છે?"],
                deadlines_to_highlight=["15 January 2026"],
                disclaimer=DISCLAIMERS["gu"],
            )
        return self.analyze_document("", target_language, simple_mode)

    def simplify_analysis(
        self,
        source_analysis: dict,
        target_language: str,
        correction_note: str | None = None,
    ):
        return self.translate_analysis(source_analysis, target_language, simple_mode=True)

    def answer_question(self, document_text: str, question: str, language: str):
        q_lower = question.lower()
        if "pet" in q_lower:
            return ChatModelOutput(
                answer=NOT_FOUND_MESSAGES[language],
                found_in_document=False,
                citations=[],
            )
        if "should i sign" in q_lower:
            return ChatModelOutput(
                answer="The agreement sets rent at Rs. 12,000 and includes a 6-month deposit forfeiture clause.",
                found_in_document=True,
                citations=[
                    ChatCitationOutput(
                        page=1,
                        line_ids=["P1-L013"],
                        quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                    )
                ],
                is_decision_request=True,
                professional_guidance_note="Samjho cannot advise whether you should sign. Consider discussing unclear terms with a qualified legal professional.",
            )
        return ChatModelOutput(
            answer="The monthly rent is Rs. 12,000/-.",
            found_in_document=True,
            citations=[
                ChatCitationOutput(
                    page=1,
                    line_ids=["P1-L013"],
                    quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                )
            ],
        )

    def compare_documents(self, old_text: str, new_text: str, language: str):
        return ComparisonModelOutput(
            summary="Rent increased from Rs. 12,000 to Rs. 13,500 and notice period doubled.",
            changes=[
                ComparisonChangeOutput(
                    change_type="modified_amount",
                    title="Monthly Rent Increased",
                    explanation="Monthly rent increased by Rs. 1,500.",
                    old_value="Rs. 12,000/-",
                    new_value="Rs. 13,500/-",
                    old_page=1,
                    old_line_ids=["P1-L013"],
                    old_quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                    new_page=1,
                    new_line_ids=["P1-L013"],
                    new_quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 13,500/-",
                )
            ],
        )


def test_landing_and_health_without_api_key():
    app = create_app({"TESTING": True, "GEMINI_API_KEY": ""})
    client = app.test_client()

    r_home = client.get("/")
    assert r_home.status_code == 200

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.get_json()["gemini_configured"] is False

    r_sample = client.get("/api/sample")
    assert r_sample.status_code == 200
    assert r_sample.get_json()["available"] is True

    # Attempting analysis without API key returns safe 503 JSON error
    r_analyze = client.post("/api/analyze", data={"use_sample": "true", "language": "en"})
    assert r_analyze.status_code == 503
    assert "GEMINI_API_KEY" in r_analyze.get_json()["error"]


def test_sample_pdf_multilingual_and_grounded_qa():
    app = create_app({"TESTING": True}, gemini_service=MockGeminiService())
    client = app.test_client()

    # 1. Analyze fictional 2-page sample PDF in English
    res = client.post("/api/analyze", data={"use_sample": "true", "language": "en"})
    assert res.status_code == 200
    payload = res.get_json()
    doc_id = payload["document"]["document_id"]
    assert payload["document"]["page_count"] == 2
    assert payload["analysis"]["key_facts"][0]["verified"] is True
    assert payload["analysis"]["concerns"][0]["verified"] is True
    assert len(payload["analysis"]["suggested_questions"]) == 2
    assert "15 January 2026" in payload["analysis"]["deadlines_to_highlight"]

    # 2. Switch to Hindi and Gujarati without re-uploading
    for lang in ("hi", "gu"):
        r_tr = client.post(
            "/api/translate",
            json={"document_id": doc_id, "language": lang, "simple_mode": True},
        )
        assert r_tr.status_code == 200
        assert r_tr.get_json()["analysis"]["language"] == lang
        assert r_tr.get_json()["analysis"]["simple_mode"] is True
        assert r_tr.get_json()["analysis"]["suggested_questions"][0].startswith(f"[{lang}]")

    # 3. Grounded Q&A: answerable, unanswerable, and decision request
    r_q1 = client.post(
        "/api/ask",
        json={"document_id": doc_id, "question": "What is the monthly rent?", "language": "en"},
    )
    assert r_q1.status_code == 200
    assert r_q1.get_json()["found_in_document"] is True
    assert r_q1.get_json()["citations"][0]["verified"] is True

    for lang in ("en", "hi", "gu"):
        r_absent = client.post(
            "/api/ask",
            json={"document_id": doc_id, "question": "Are pets allowed?", "language": lang},
        )
        assert r_absent.status_code == 200
        assert r_absent.get_json()["found_in_document"] is False
        assert r_absent.get_json()["answer"] == NOT_FOUND_MESSAGES[lang]

    r_dec = client.post(
        "/api/ask",
        json={"document_id": doc_id, "question": "Should I sign this contract?", "language": "en"},
    )
    assert r_dec.status_code == 200
    assert r_dec.get_json()["is_decision_request"] is True
    assert r_dec.get_json()["professional_guidance_note"]


def test_photographed_pages_and_unreadable_photo_rejection():
    app = create_app({"TESTING": True}, gemini_service=MockGeminiService())
    client = app.test_client()

    samples_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "samples")
    with open(os.path.join(samples_dir, "sample_rental_v1_page_1.jpg"), "rb") as f1, open(
        os.path.join(samples_dir, "sample_rental_v1_page_2.jpg"), "rb"
    ) as f2:
        res = client.post(
            "/api/analyze",
            data={
                "language": "en",
                "files": [
                    (io.BytesIO(f1.read()), "page1.jpg"),
                    (io.BytesIO(f2.read()), "page2.jpg"),
                ],
            },
            content_type="multipart/form-data",
        )
    assert res.status_code == 200
    assert res.get_json()["document"]["is_machine_transcribed"] is True

    # Unreadable photo test
    class UnreadableGemini(MockGeminiService):
        def transcribe_images(self, image_payloads):
            return TranscriptionModelOutput(
                pages=[TranscribedPage(page=1, lines=["[unreadable]"], quality_sufficient=False)]
            )

    app_bad = create_app({"TESTING": True}, gemini_service=UnreadableGemini())
    client_bad = app_bad.test_client()
    img = Image.new("RGB", (100, 100), color="gray")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    r_bad = client_bad.post(
        "/api/analyze",
        data={"language": "en", "files": (buf, "blurry.jpg")},
        content_type="multipart/form-data",
    )
    assert r_bad.status_code == 400
    assert "blurry or unreadable" in r_bad.get_json()["error"]


def test_gemini_error_handling_timeout_rate_limit_invalid_json():
    class FailingGemini(MockGeminiService):
        def __init__(self, status_code: int, message: str):
            self._err = GeminiServiceError(message, status_code=status_code)

        def analyze_document(self, *args, **kwargs):
            raise self._err

    for code, msg in [(429, "rate limit"), (504, "timed out"), (502, "invalid response format")]:
        app = create_app({"TESTING": True}, gemini_service=FailingGemini(code, msg))
        res = app.test_client().post("/api/analyze", data={"use_sample": "true"})
        assert res.status_code == code
        assert msg in res.get_json()["error"]


def test_gemini_service_retries_once_on_invalid_json(monkeypatch):
    class FakeResponse:
        def __init__(self, text):
            self.text = text

    calls = {"count": 0}

    class FakeModels:
        def generate_content(self, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                return FakeResponse("{bad json")
            return FakeResponse(
                '{"answer": "The document doesn\'t say.", "found_in_document": false, "citations": []}'
            )

    class FakeClient:
        models = FakeModels()

    svc = GeminiService(api_key="dummy-key", model="gemini-3.8-flash")
    monkeypatch.setattr(svc, "_get_client", lambda: FakeClient())
    out = svc.answer_question("[P1-L001] Hello", "What is rent?", "en")
    assert calls["count"] == 2
    assert out.found_in_document is False


def test_calendar_export_and_version_comparison():
    app = create_app({"TESTING": True}, gemini_service=MockGeminiService())
    client = app.test_client()

    # Valid explicit date
    r_cal = client.post(
        "/api/calendar",
        json={"title": "Lease Start", "deadline": "15 January 2026", "description": "Move in"},
    )
    assert r_cal.status_code == 200
    assert "text/calendar" in r_cal.content_type
    assert b"DTSTART;VALUE=DATE:20260115" in r_cal.data

    # Ambiguous/conditional date rejected without confirmation
    r_amb = client.post(
        "/api/calendar",
        json={"title": "Rent Due", "deadline": "5th of every month"},
    )
    assert r_amb.status_code == 400

    # Sample comparison
    r_cmp = client.post(
        "/api/compare",
        data={"use_sample_comparison": "true", "language": "en"},
    )
    assert r_cmp.status_code == 200
    cmp_data = r_cmp.get_json()
    assert cmp_data["changes"][0]["old_verified"] is True
    assert cmp_data["changes"][0]["new_verified"] is True


def test_different_document_types_produce_distinct_suggested_questions():
    class DynamicMockGemini(MockGeminiService):
        def analyze_document(self, document_text: str, language: str, simple_mode: bool = False):
            if "electricity" in document_text.lower():
                return AnalysisModelOutput(
                    document_type="Electricity Bill",
                    language=language,
                    summary="Monthly electricity bill due before 20 December 2026.",
                    suggested_questions=[
                        "What is the total payable amount?",
                        "What is the payment deadline?",
                    ],
                    deadlines_to_highlight=["20 December 2026"],
                    disclaimer=DISCLAIMERS[language],
                )
            return AnalysisModelOutput(
                document_type="College Circular",
                language=language,
                summary="Exam form submission before 25 December 2026.",
                suggested_questions=[
                    "When is the examination?",
                    "What documents do I need to submit?",
                ],
                deadlines_to_highlight=["25 December 2026"],
                disclaimer=DISCLAIMERS[language],
            )

    app = create_app({"TESTING": True}, gemini_service=DynamicMockGemini())
    client = app.test_client()

    r_bill = client.post(
        "/api/analyze",
        json={"pasted_text": "Electricity Bill No 991. Total payable Rs. 2,450 before 20 December 2026."},
    )
    assert r_bill.status_code == 200
    assert r_bill.get_json()["analysis"]["suggested_questions"][0] == "What is the total payable amount?"

    r_circ = client.post(
        "/api/analyze",
        json={"pasted_text": "College Circular: Submit semester exam form before 25 December 2026."},
    )
    assert r_circ.status_code == 200
    assert r_circ.get_json()["analysis"]["suggested_questions"][0] == "When is the examination?"


def test_daily_quota_vs_temporary_rate_limit_retry(monkeypatch):
    from google.genai import errors as genai_errors

    assert _is_daily_quota_error("Generate content requests per day limit exceeded on Free Tier. Please retry in 35m38s.") is True
    assert _is_daily_quota_error("Rate limit exceeded. Please retry in 2.5s.") is False

    # Daily quota error must NOT retry
    daily_calls = {"count": 0}

    class DailyQuotaModels:
        def generate_content(self, **kwargs):
            daily_calls["count"] += 1
            err = genai_errors.APIError(
                429,
                {"error": {"message": "Generate content requests per day limit exceeded on Free Tier. Please retry in 35m0s."}},
            )
            raise err

    class DailyClient:
        models = DailyQuotaModels()

    svc = GeminiService(api_key="dummy", model="gemini-3.5-flash-lite")
    monkeypatch.setattr(svc, "_get_client", lambda: DailyClient())
    try:
        svc.answer_question("[P1-L001] Rent is 12000.", "What is rent?", "en")
        assert False, "Expected GeminiServiceError"
    except GeminiServiceError as exc:
        assert exc.status_code == 429
        assert "Daily AI API quota" in exc.message
        assert daily_calls["count"] == 1  # No retry on daily quota exhaustion

    # Temporary rate limit MUST retry once
    temp_calls = {"count": 0}

    class TempResp:
        text = '{"answer": "The document doesn\'t say.", "found_in_document": false, "citations": []}'

    class TempRateModels:
        def generate_content(self, **kwargs):
            temp_calls["count"] += 1
            if temp_calls["count"] == 1:
                raise genai_errors.APIError(
                    429,
                    {"error": {"message": "Rate limit exceeded. Please retry in 0.05s."}},
                )
            return TempResp()

    class TempClient:
        models = TempRateModels()

    svc2 = GeminiService(api_key="dummy", model="gemini-3.5-flash-lite")
    monkeypatch.setattr(svc2, "_get_client", lambda: TempClient())
    out = svc2.answer_question("[P1-L001] Rent is 12000.", "Pets?", "en")
    assert temp_calls["count"] == 2
    assert out.found_in_document is False
