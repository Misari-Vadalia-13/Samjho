"""Tests for genuine language simplification in Simple Mode across EN, HI, and GU."""

import os

from app import create_app
from prompts.analysis import DISCLAIMERS
from schemas.analysis import (
    AnalysisModelOutput,
    ChecklistItemOutput,
    ConcernItemOutput,
    KeyFactOutput,
)


class _SimpleModeMockGemini:
    is_configured = True
    model_name = "gemini-3.5-flash-lite"

    def __init__(self):
        self.analyze_calls = 0
        self.simplify_calls = 0
        self.translate_calls = 0

    def analyze_document(self, document_text: str, language: str, simple_mode: bool = False):
        self.analyze_calls += 1
        return AnalysisModelOutput(
            document_type="Rental Agreement",
            language=language,
            summary="The Tenant must remit the monthly rent prior to the 5th day of each calendar month to avoid late fee accrual.",
            key_facts=[
                KeyFactOutput(
                    category="amounts_payments",
                    label="Monthly Rent Obligation",
                    original_value="Rs. 12,000/-",
                    explanation="The Tenant is obligated to remit Rs. 12,000 per month.",
                    page=1,
                    line_ids=["P1-L013"],
                    quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                )
            ],
            checklist=[
                ChecklistItemOutput(
                    action="Remit monthly rent",
                    description="Submit Rs. 12,000 before the stipulated 5th day deadline.",
                    deadline="5th day of each calendar month",
                    action_type="required",
                    page=1,
                    line_ids=["P1-L014"],
                    quote="(Rupees Twelve Thousand only) on or before the 5th day of each calendar month.",
                )
            ],
            concerns=[
                ConcernItemOutput(
                    title="Security Deposit Forfeiture",
                    category="potential_concern",
                    reason="Early termination prior to 6 months triggers full forfeiture.",
                    possible_consequence="You may forfeit Rs. 36,000.",
                    question_to_ask="Could you clarify whether partial deductions apply?",
                    page=2,
                    line_ids=["P2-L009", "P2-L010"],
                    quote="8. EARLY EXIT & DEPOSIT FORFEITURE: If the Tenant vacates the premises before completing 6 months of stay, the entire security deposit of Rs. 36,000/-",
                )
            ],
            suggested_questions=["When must the monthly rent be remitted?"],
            deadlines_to_highlight=["5th day of each calendar month"],
            disclaimer=DISCLAIMERS[language],
        )

    def simplify_analysis(
        self,
        source_analysis: dict,
        target_language: str,
        correction_note: str | None = None,
    ):
        self.simplify_calls += 1
        if target_language == "hi":
            return AnalysisModelOutput(
                document_type="किराया समझौता",
                language="hi",
                summary="हर महीने की 5 तारीख से पहले ₹12,000 किराया दें। देर होने पर रोज़ जुर्माना लगेगा।",
                key_facts=[
                    KeyFactOutput(
                        category="amounts_payments",
                        label="हर महीने का किराया",
                        original_value="Rs. 12,000/-",
                        explanation="आपको हर महीने ₹12,000 देने होंगे।",
                        page=1,
                        line_ids=["P1-L013"],
                        quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                    )
                ],
                checklist=[
                    ChecklistItemOutput(
                        action="5 तारीख से पहले किराया दें",
                        description="हर महीने की 5 तारीख से पहले ₹12,000 जमा करें।",
                        deadline="5 तारीख",
                        action_type="required",
                        page=1,
                        line_ids=["P1-L014"],
                        quote="(Rupees Twelve Thousand only) on or before the 5th day of each calendar month.",
                    )
                ],
                concerns=[
                    ConcernItemOutput(
                        title="जमा पैसे डूबने का नियम",
                        category="potential_concern",
                        reason="6 महीने से पहले घर छोड़ने पर पूरे ₹36,000 वापस नहीं मिलेंगे।",
                        possible_consequence="आपके ₹36,000 जा सकते हैं।",
                        question_to_ask="क्या कम समय रहने पर कुछ पैसे वापस मिल सकते हैं?",
                        page=2,
                        line_ids=["P2-L009", "P2-L010"],
                        quote="8. EARLY EXIT & DEPOSIT FORFEITURE: If the Tenant vacates the premises before completing 6 months of stay, the entire security deposit of Rs. 36,000/-",
                    )
                ],
                suggested_questions=["किराया किस तारीख तक देना है?"],
                deadlines_to_highlight=["5 तारीख"],
                disclaimer=DISCLAIMERS["hi"],
            )
        if target_language == "gu":
            return AnalysisModelOutput(
                document_type="ભાડા કરાર",
                language="gu",
                summary="દર મહિનાની 5 તારીખ પહેલાં ₹12,000 ભાડું ચૂકવો. મોડું થશે તો રોજનો દંડ લાગશે.",
                key_facts=[
                    KeyFactOutput(
                        category="amounts_payments",
                        label="દર મહિનાનું ભાડું",
                        original_value="Rs. 12,000/-",
                        explanation="તમારે દર મહિને ₹12,000 આપવા પડશે.",
                        page=1,
                        line_ids=["P1-L013"],
                        quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                    )
                ],
                checklist=[
                    ChecklistItemOutput(
                        action="5 તારીખ પહેલાં ભાડું ચૂકવો",
                        description="દર મહિનાની 5 તારીખ પહેલાં ₹12,000 જમા કરો.",
                        deadline="5 તારીખ",
                        action_type="required",
                        page=1,
                        line_ids=["P1-L014"],
                        quote="(Rupees Twelve Thousand only) on or before the 5th day of each calendar month.",
                    )
                ],
                concerns=[
                    ConcernItemOutput(
                        title="ડિપોઝિટ જપ્ત થવાનો નિયમ",
                        category="potential_concern",
                        reason="6 મહિના પહેલાં ઘર ખાલી કરશો તો પૂરા ₹36,000 પાછા નહીં મળે.",
                        possible_consequence="તમારા ₹36,000 જઈ શકે છે.",
                        question_to_ask="શું વહેલા ખાલી કરવા પર થોડા પૈસા પાછા મળી શકે?",
                        page=2,
                        line_ids=["P2-L009", "P2-L010"],
                        quote="8. EARLY EXIT & DEPOSIT FORFEITURE: If the Tenant vacates the premises before completing 6 months of stay, the entire security deposit of Rs. 36,000/-",
                    )
                ],
                suggested_questions=["ભાડું કઈ તારીખ સુધીમાં ચૂકવવાનું છે?"],
                deadlines_to_highlight=["5 તારીખ"],
                disclaimer=DISCLAIMERS["gu"],
            )

        return AnalysisModelOutput(
            document_type="Rental Agreement",
            language="en",
            summary="Pay Rs. 12,000 rent before the 5th day of every month. If you pay late, you pay extra money each day.",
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
                    action="Pay rent on time",
                    description="Pay Rs. 12,000 before the 5th day of each month.",
                    deadline="5th day of each month",
                    action_type="required",
                    page=1,
                    line_ids=["P1-L014"],
                    quote="(Rupees Twelve Thousand only) on or before the 5th day of each calendar month.",
                )
            ],
            concerns=[
                ConcernItemOutput(
                    title="Losing your deposit",
                    category="potential_concern",
                    reason="If you leave before 6 months, you lose all Rs. 36,000 of your deposit.",
                    possible_consequence="You could lose Rs. 36,000.",
                    question_to_ask="Can I get part of my deposit back if I leave early?",
                    page=2,
                    line_ids=["P2-L009", "P2-L010"],
                    quote="8. EARLY EXIT & DEPOSIT FORFEITURE: If the Tenant vacates the premises before completing 6 months of stay, the entire security deposit of Rs. 36,000/-",
                )
            ],
            suggested_questions=["When do I need to pay rent?"],
            deadlines_to_highlight=["5th day of each month"],
            disclaimer=DISCLAIMERS["en"],
        )


def test_simple_mode_rewrites_wording_in_en_hi_gu_and_uses_cache():
    gemini = _SimpleModeMockGemini()
    app = create_app({"TESTING": True}, gemini_service=gemini)
    client = app.test_client()

    # 1. Analyze normal English
    r_init = client.post("/api/analyze", data={"use_sample": "true", "language": "en"})
    assert r_init.status_code == 200
    doc_id = r_init.get_json()["document"]["document_id"]
    normal_summary = r_init.get_json()["analysis"]["summary"]
    assert "remit" in normal_summary

    # 2. Enable Simple Mode -> calls simplify_analysis, NOT analyze_document
    r_s_en = client.post(
        "/api/translate",
        json={"document_id": doc_id, "language": "en", "simple_mode": True},
    )
    assert r_s_en.status_code == 200
    s_en = r_s_en.get_json()["analysis"]
    assert s_en["simple_mode"] is True
    assert s_en["summary"] != normal_summary
    assert "Pay Rs. 12,000 rent" in s_en["summary"]
    assert s_en["key_facts"][0]["verified"] is True
    assert s_en["checklist"][0]["id"] == "task-1"
    assert gemini.analyze_calls == 1
    assert gemini.simplify_calls == 1

    # 3. Uncheck Simple Mode -> instant cache hit, 0 Gemini calls
    r_back = client.post(
        "/api/translate",
        json={"document_id": doc_id, "language": "en", "simple_mode": False},
    )
    assert r_back.status_code == 200
    assert r_back.get_json()["cached"] is True
    assert r_back.get_json()["analysis"]["summary"] == normal_summary
    assert gemini.simplify_calls == 1

    # 4. Simple Mode in Hindi and Gujarati
    r_s_hi = client.post(
        "/api/translate",
        json={"document_id": doc_id, "language": "hi", "simple_mode": True},
    )
    assert r_s_hi.status_code == 200
    assert "₹12,000" in r_s_hi.get_json()["analysis"]["summary"]

    r_s_gu = client.post(
        "/api/translate",
        json={"document_id": doc_id, "language": "gu", "simple_mode": True},
    )
    assert r_s_gu.status_code == 200
    assert "₹12,000" in r_s_gu.get_json()["analysis"]["summary"]


def test_css_simple_mode_does_not_change_font_size():
    css_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "css", "style.css")
    with open(css_path, encoding="utf-8") as f:
        css = f.read()
    assert "body.simple-mode" not in css
