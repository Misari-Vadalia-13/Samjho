"""Tests for cross-instance persistence (Upstash Redis), Simple Mode, expiration, and session security."""

import time
import requests

from app import create_app
from prompts.analysis import DISCLAIMERS
from schemas.analysis import AnalysisModelOutput, ChatCitationOutput, ChatModelOutput, KeyFactOutput


class _MockGemini:
    is_configured = True
    model_name = "gemini-3.5-flash-lite"

    def analyze_document(self, document_text: str, language: str, simple_mode: bool = False):
        return AnalysisModelOutput(
            document_type="Rental Agreement",
            language=language,
            summary=f"[{'simple' if simple_mode else 'normal'}] Rent is Rs. 12,000.",
            key_facts=[
                KeyFactOutput(
                    category="amounts_payments",
                    label="Monthly Rent",
                    original_value="Rs. 12,000/-",
                    explanation="Pay Rs. 12,000 monthly.",
                    page=1,
                    line_ids=["P1-L013"],
                    quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                )
            ],
            suggested_questions=["What is the monthly rent?"],
            disclaimer=DISCLAIMERS[language],
        )

    def translate_analysis(
        self,
        source_analysis: dict,
        target_language: str,
        simple_mode: bool = False,
        correction_note: str | None = None,
    ):
        if target_language == "gu":
            return AnalysisModelOutput(
                document_type="ભાડા કરાર",
                language="gu",
                summary="માસિક ભાડું ₹12,000 છે.",
                key_facts=[
                    KeyFactOutput(
                        category="amounts_payments",
                        label="માસિક ભાડું",
                        original_value="Rs. 12,000/-",
                        explanation="દર મહિને ₹12,000 ચૂકવવા.",
                        page=1,
                        line_ids=["P1-L013"],
                        quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                    )
                ],
                suggested_questions=["માસિક ભાડું કેટલું છે?"],
                disclaimer=DISCLAIMERS["gu"],
            )
        return self.analyze_document("", target_language, simple_mode)

    def simplify_analysis(
        self,
        source_analysis: dict,
        target_language: str,
        correction_note: str | None = None,
    ):
        return self.analyze_document("", target_language, simple_mode=True)

    def answer_question(self, document_text: str, question: str, language: str):
        return ChatModelOutput(
            answer="Monthly rent is Rs. 12,000/-.",
            found_in_document=True,
            citations=[
                ChatCitationOutput(
                    page=1,
                    line_ids=["P1-L013"],
                    quote="3. MONTHLY RENT: The Tenant shall pay a monthly rent of Rs. 12,000/-",
                )
            ],
        )


class _FakeUpstashResp:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class _SharedFakeUpstash:
    """Simulates Upstash Redis REST API across multiple serverless instances."""

    def __init__(self):
        self.kv: dict[str, tuple[str, float | None]] = {}
        self.now = time.time()
        self.fail_next = False

    def post(self, url, headers=None, json=None, timeout=8):
        if self.fail_next:
            raise requests.ConnectionError("Simulated Redis outage")

        cmd = json[0].upper()
        key = json[1] if len(json) > 1 else None

        # Purge expired keys
        if key and key in self.kv:
            _, exp = self.kv[key]
            if exp is not None and self.now >= exp:
                del self.kv[key]

        if cmd == "PING":
            return _FakeUpstashResp(200, {"result": "PONG"})
        if cmd == "SET":
            val = json[2]
            ex = None
            if len(json) >= 5 and str(json[3]).upper() == "EX":
                ex = self.now + int(json[4])
            self.kv[key] = (val, ex)
            return _FakeUpstashResp(200, {"result": "OK"})
        if cmd == "GET":
            entry = self.kv.get(key)
            return _FakeUpstashResp(200, {"result": entry[0] if entry else None})
        if cmd == "DEL":
            existed = 1 if key in self.kv else 0
            self.kv.pop(key, None)
            return _FakeUpstashResp(200, {"result": existed})
        return _FakeUpstashResp(400, {"error": "Unsupported command"})


def test_cross_instance_serverless_persistence_simple_mode_and_expiry(monkeypatch):
    fake_redis = _SharedFakeUpstash()
    monkeypatch.setattr("services.document_store.requests.post", fake_redis.post)
    monkeypatch.setattr("services.document_store.time.time", lambda: fake_redis.now)

    shared_cfg = {
        "TESTING": True,
        "SECRET_KEY": "consistent-production-secret-key",
        "SECRET_KEY_CONFIGURED": True,
        "UPSTASH_REDIS_REST_URL": "https://fake-upstash.example.com",
        "UPSTASH_REDIS_REST_TOKEN": "fake-token",
        "DOCUMENT_TTL_MINUTES": 30,
    }

    # Simulate two independent serverless function instances
    instance_1 = create_app(shared_cfg, gemini_service=_MockGemini())
    instance_2 = create_app(shared_cfg, gemini_service=_MockGemini())

    c1 = instance_1.test_client()
    c2 = instance_2.test_client()

    # 1. Analyze on Instance 1
    r_init = c1.post("/api/analyze", data={"use_sample": "true", "language": "en"})
    assert r_init.status_code == 200
    doc_id = r_init.get_json()["document"]["document_id"]

    # Copy session cookie to Instance 2 client (simulating same browser hitting another Vercel instance)
    cookie_val = c1.get_cookie("session")
    assert cookie_val is not None
    c2.set_cookie("session", cookie_val.value)

    # 2. Enable Simple Mode on Instance 2
    r_simple = c2.post(
        "/api/translate",
        json={"document_id": doc_id, "language": "en", "simple_mode": True},
    )
    assert r_simple.status_code == 200
    assert r_simple.get_json()["analysis"]["simple_mode"] is True

    # Cached Simple Mode hit on Instance 1
    r_simple_cached = c1.post(
        "/api/translate",
        json={"document_id": doc_id, "language": "en", "simple_mode": True},
    )
    assert r_simple_cached.status_code == 200
    assert r_simple_cached.get_json()["cached"] is True

    # 3. Switch to Gujarati on Instance 2 and ask a question
    r_gu = c2.post("/api/translate", json={"document_id": doc_id, "language": "gu"})
    assert r_gu.status_code == 200
    assert r_gu.get_json()["analysis"]["language"] == "gu"

    r_ask = c2.post(
        "/api/ask",
        json={"document_id": doc_id, "question": "What is rent?", "language": "en"},
    )
    assert r_ask.status_code == 200
    assert r_ask.get_json()["found_in_document"] is True

    # 4. Cross-session user on Instance 2 must be rejected
    attacker = instance_2.test_client()
    assert attacker.post("/api/ask", json={"document_id": doc_id, "question": "Rent?"}).status_code == 404

    # 5. Simultaneous second user has isolated session
    user_b = instance_2.test_client()
    r_b = user_b.post("/api/analyze", json={"pasted_text": "Electricity Bill Rs. 1,500 due 20 Dec 2026."})
    assert r_b.status_code == 200
    doc_b = r_b.get_json()["document"]["document_id"]
    assert doc_b != doc_id

    # 6. Delete removes document from Redis (before TTL expiry)
    r_del = user_b.delete(f"/api/document/{doc_b}")
    assert r_del.status_code == 200
    assert user_b.post("/api/ask", json={"document_id": doc_b, "question": "Bill?"}).status_code == 404

    # 7. Temporary Redis outage returns 503 (not 404)
    fake_redis.fail_next = True
    r_outage = c2.post("/api/ask", json={"document_id": doc_id, "question": "Rent?"})
    assert r_outage.status_code == 503
    fake_redis.fail_next = False

    # 8. Genuine TTL expiration returns 404
    fake_redis.now += 31 * 60
    r_exp = c2.post("/api/ask", json={"document_id": doc_id, "question": "Rent?"})
    assert r_exp.status_code == 404


def test_missing_production_secret_key_returns_clear_503():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "",
            "SECRET_KEY_CONFIGURED": False,
        },
        gemini_service=_MockGemini(),
    )
    client = app.test_client()
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.get_json()["session_configured"] is False

    r_an = client.post("/api/analyze", data={"use_sample": "true"})
    assert r_an.status_code == 503
    assert "FLASK_SECRET_KEY" in r_an.get_json()["error"]
