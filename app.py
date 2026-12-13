"""Samjho - Understand Before You Sign.

Main Flask application with source-grounded document analysis,
multilingual explanations, grounded Q&A, clause awareness, and privacy controls.
"""

from __future__ import annotations

import logging
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from typing import Any

from flask import Flask, Response, jsonify, render_template, request, session

from config import Config
from services.analysis_service import AnalysisService
from services.calendar_service import CalendarExportError, generate_ics_event
from services.document_parser import (
    DocumentValidationError,
    parse_pasted_text,
    parse_uploaded_files,
)
from services.document_store import DocumentStoreError, create_document_store
from services.gemini_service import GeminiService, GeminiServiceError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("samjho")


class RateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self._window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self._max_requests:
                return False
            q.append(now)
            return True


def _get_or_create_session_id() -> str:
    sid = session.get("sid")
    if not sid or not isinstance(sid, str):
        sid = secrets.token_urlsafe(24)
        session["sid"] = sid
    return sid


def _json_error(message: str, status_code: int = 400) -> tuple[Response, int]:
    return jsonify({"error": message, "status": status_code}), status_code


def _validate_language(lang: str | None) -> str:
    cleaned = (lang or "en").strip().lower()
    if cleaned not in Config.SUPPORTED_LANGUAGES:
        return "en"
    return cleaned


def _parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in {"1", "true", "yes", "on"}
    return False


def create_app(
    test_config: dict[str, Any] | None = None,
    gemini_service: GeminiService | None = None,
) -> Flask:
    """Application factory for Samjho."""
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    store = create_document_store(
        ttl_minutes=app.config["DOCUMENT_TTL_MINUTES"],
        max_documents=app.config["MAX_STORED_DOCUMENTS"],
        upstash_url=app.config.get("UPSTASH_REDIS_REST_URL", ""),
        upstash_token=app.config.get("UPSTASH_REDIS_REST_TOKEN", ""),
    )
    rate_limiter = RateLimiter(
        max_requests=app.config["RATE_LIMIT_REQUESTS"],
        window_seconds=app.config["RATE_LIMIT_WINDOW_SECONDS"],
    )
    gemini = gemini_service or GeminiService(
        api_key=app.config["GEMINI_API_KEY"],
        model=app.config["GEMINI_MODEL"],
        timeout_seconds=app.config["GEMINI_TIMEOUT_SECONDS"],
    )
    analysis_service = AnalysisService(gemini=gemini)

    app.extensions["samjho_store"] = store
    app.extensions["samjho_gemini"] = gemini
    app.extensions["samjho_analysis"] = analysis_service
    bg_semaphore = threading.Semaphore(1)
    bg_disabled = {"flag": False}

    def _schedule_background_translations(
        doc_id: str,
        owner_sid: str,
        initial_lang: str,
        simple_mode: bool,
    ) -> None:
        """Optionally pre-warm remaining languages in background (disabled by default)."""
        if (
            not app.config.get("ENABLE_BACKGROUND_TRANSLATION", False)
            or app.config.get("TESTING")
            or bg_disabled["flag"]
            or not gemini.is_configured
        ):
            return

        remaining = [lang for lang in Config.SUPPORTED_LANGUAGES if lang != initial_lang]

        def _worker() -> None:
            for target_lang in remaining:
                if bg_disabled["flag"]:
                    return
                doc = store.get_document(doc_id, owner_sid)
                if doc is None:
                    return
                if not bg_semaphore.acquire(timeout=2):
                    return
                try:
                    with doc.lock:
                        if (target_lang, simple_mode) in doc.analyses:
                            continue
                        base = next(iter(doc.analyses.values()), None)
                        if base is None:
                            continue
                        res = analysis_service.translate_analysis(
                            doc=doc,
                            base_analysis=base,
                            target_language=target_lang,
                            simple_mode=simple_mode,
                        )
                        doc.analyses[(target_lang, simple_mode)] = res.model_dump()
                except GeminiServiceError as exc:
                    if exc.status_code == 429:
                        bg_disabled["flag"] = True
                        return
                except Exception:
                    return
                finally:
                    bg_semaphore.release()

        t = threading.Thread(target=_worker, daemon=True)
        t.start()

    @app.after_request
    def add_security_headers(response: Response) -> Response:
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' https://unpkg.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: blob:; "
            "connect-src 'self'; "
            "frame-ancestors 'none';"
        )
        return response

    def _check_session_config() -> tuple[Response, int] | None:
        if not app.config.get("SECRET_KEY_CONFIGURED", True) or not app.config.get("SECRET_KEY"):
            return _json_error(
                "Server configuration error: FLASK_SECRET_KEY is not set in the production environment.",
                503,
            )
        return None

    def _check_rate_limit() -> tuple[Response, int] | None:
        sid = _get_or_create_session_id()
        client_key = f"{sid}:{request.remote_addr or 'local'}"
        if not rate_limiter.allow(client_key):
            return _json_error(
                "Too many requests. Please wait a moment before trying again.",
                429,
            )
        return None

    @app.errorhandler(413)
    def handle_request_too_large(_err: Any) -> tuple[Response, int]:
        max_mb = app.config["MAX_UPLOAD_MB"]
        return _json_error(
            f"Upload exceeds the maximum allowed size of {max_mb} MB.",
            413,
        )

    @app.errorhandler(500)
    def handle_internal_error(_err: Any) -> tuple[Response, int]:
        return _json_error(
            "An unexpected server error occurred. Please try again.",
            500,
        )

    @app.get("/")
    def index() -> str:
        _get_or_create_session_id()
        return render_template(
            "index.html",
            max_upload_mb=app.config["MAX_UPLOAD_MB"],
            max_pdf_pages=app.config["MAX_PDF_PAGES"],
            gemini_configured=gemini.is_configured,
        )

    @app.get("/health")
    def health() -> Response:
        return jsonify(
            {
                "status": "ok",
                "gemini_configured": gemini.is_configured,
                "session_configured": bool(
                    app.config.get("SECRET_KEY_CONFIGURED", True) and app.config.get("SECRET_KEY")
                ),
                "storage_backend": store.backend_name,
                "model": gemini.model_name,
                "active_documents": store.count(),
            }
        )

    @app.get("/api/sample")
    def get_sample_info() -> Response:
        sample_path = os.path.join(app.config["SAMPLES_DIR"], "sample_rental_agreement.pdf")
        v2_path = os.path.join(app.config["SAMPLES_DIR"], "sample_rental_agreement_v2.pdf")
        return jsonify(
            {
                "available": os.path.isfile(sample_path),
                "filename": "sample_rental_agreement.pdf",
                "comparison_available": os.path.isfile(v2_path),
                "comparison_filename": "sample_rental_agreement_v2.pdf",
                "note": "Fictional two-page Indian rental agreement for demonstration only.",
            }
        )

    @app.post("/api/analyze")
    def analyze_document() -> tuple[Response, int] | Response:
        cfg_err = _check_session_config()
        if cfg_err:
            return cfg_err
        limited = _check_rate_limit()
        if limited:
            return limited

        sid = _get_or_create_session_id()
        language = _validate_language(
            request.form.get("language")
            or (request.get_json(silent=True) or {}).get("language")
        )
        simple_mode = _parse_bool(
            request.form.get("simple_mode")
            or (request.get_json(silent=True) or {}).get("simple_mode")
        )
        use_sample = _parse_bool(
            request.form.get("use_sample")
            or (request.get_json(silent=True) or {}).get("use_sample")
        )

        try:
            if use_sample:
                sample_path = os.path.join(app.config["SAMPLES_DIR"], "sample_rental_agreement.pdf")
                if not os.path.isfile(sample_path):
                    return _json_error("Sample rental agreement file is not available.", 404)
                with open(sample_path, "rb") as f:
                    sample_bytes = f.read()
                parsed = parse_uploaded_files(
                    files=[("sample_rental_agreement.pdf", "application/pdf", sample_bytes)],
                    max_total_bytes=app.config["MAX_CONTENT_LENGTH"],
                    max_pdf_pages=app.config["MAX_PDF_PAGES"],
                    max_image_files=app.config["MAX_IMAGE_FILES"],
                )
            elif request.files.getlist("files"):
                uploaded = request.files.getlist("files")
                file_tuples = [
                    (
                        f.filename or "uploaded_file",
                        f.mimetype or "",
                        f.read(),
                    )
                    for f in uploaded
                ]
                parsed = parse_uploaded_files(
                    files=file_tuples,
                    max_total_bytes=app.config["MAX_CONTENT_LENGTH"],
                    max_pdf_pages=app.config["MAX_PDF_PAGES"],
                    max_image_files=app.config["MAX_IMAGE_FILES"],
                )
            else:
                pasted_text = request.form.get("pasted_text")
                if pasted_text is None:
                    body = request.get_json(silent=True) or {}
                    pasted_text = body.get("pasted_text", "")
                parsed = parse_pasted_text(
                    text=pasted_text or "",
                    max_chars=app.config["MAX_TEXT_CHARS"],
                )

            pages, formatted_text, is_transcribed, warnings = analysis_service.prepare_document(parsed)
            stored_doc = store.create_document(
                owner_session_id=sid,
                filename=parsed.filename,
                file_type=parsed.file_type,
                size_bytes=parsed.size_bytes,
                pages=pages,
                formatted_text=formatted_text,
                is_machine_transcribed=is_transcribed,
                extraction_warnings=warnings,
            )

            try:
                result = analysis_service.run_analysis(
                    doc=stored_doc,
                    language=language,
                    simple_mode=simple_mode,
                )
            except Exception:
                # Clean up stored doc if initial analysis fails
                store.delete_document(stored_doc.document_id, sid)
                raise

            result_dict = result.model_dump()
            stored_doc.set_analysis(language, simple_mode, result_dict)
            store.save_analysis(stored_doc.document_id, sid, language, simple_mode, result_dict)
            _schedule_background_translations(
                stored_doc.document_id, sid, language, simple_mode
            )

            return jsonify(
                {
                    "document": stored_doc.to_metadata_dict(),
                    "analysis": result_dict,
                }
            )

        except DocumentValidationError as exc:
            return _json_error(str(exc), 400)
        except DocumentStoreError as exc:
            return _json_error(str(exc), 503)
        except GeminiServiceError as exc:
            return _json_error(exc.message, exc.status_code)

    @app.post("/api/translate")
    def translate_analysis() -> tuple[Response, int] | Response:
        cfg_err = _check_session_config()
        if cfg_err:
            return cfg_err
        limited = _check_rate_limit()
        if limited:
            return limited

        sid = _get_or_create_session_id()
        body = request.get_json(silent=True) or {}
        doc_id = (body.get("document_id") or "").strip()
        language = _validate_language(body.get("language"))
        simple_mode = _parse_bool(body.get("simple_mode"))

        try:
            doc = store.get_document(doc_id, sid)
        except DocumentStoreError as exc:
            return _json_error(str(exc), 503)

        if doc is None:
            return _json_error(
                "Document not found or your session has expired. Please upload the document again.",
                404,
            )

        with doc.lock:
            cached = doc.get_analysis(language, simple_mode)
            if cached is not None:
                return jsonify({"analysis": cached, "cached": True})

            # Prefer existing analysis in the target language (especially for Simple Mode)
            base_analysis = doc.get_analysis(language, False) if simple_mode else None
            if base_analysis is None:
                for (b_lang, b_simple), val in doc.analyses.items():
                    if b_simple == simple_mode:
                        base_analysis = val
                        break
            if base_analysis is None and doc.analyses:
                base_analysis = next(iter(doc.analyses.values()))

            try:
                if base_analysis is not None:
                    if simple_mode:
                        result = analysis_service.simplify_analysis(
                            doc=doc,
                            base_analysis=base_analysis,
                            target_language=language,
                        )
                    else:
                        result = analysis_service.translate_analysis(
                            doc=doc,
                            base_analysis=base_analysis,
                            target_language=language,
                            simple_mode=False,
                        )
                else:
                    result = analysis_service.run_analysis(
                        doc=doc,
                        language=language,
                        simple_mode=simple_mode,
                    )
                result_dict = result.model_dump()
                doc.set_analysis(language, simple_mode, result_dict)
                store.save_analysis(doc.document_id, sid, language, simple_mode, result_dict)
                return jsonify({"analysis": result_dict, "cached": False})
            except DocumentStoreError as exc:
                return _json_error(str(exc), 503)
            except GeminiServiceError as exc:
                return _json_error(exc.message, exc.status_code)

    @app.post("/api/ask")
    def ask_document_question() -> tuple[Response, int] | Response:
        cfg_err = _check_session_config()
        if cfg_err:
            return cfg_err
        limited = _check_rate_limit()
        if limited:
            return limited

        sid = _get_or_create_session_id()
        body = request.get_json(silent=True) or {}
        doc_id = (body.get("document_id") or "").strip()
        question = (body.get("question") or "").strip()
        language = _validate_language(body.get("language"))

        if not question:
            return _json_error("Please enter a question.", 400)
        if len(question) > 1000:
            return _json_error("Question is too long (maximum 1,000 characters).", 400)

        try:
            doc = store.get_document(doc_id, sid)
        except DocumentStoreError as exc:
            return _json_error(str(exc), 503)

        if doc is None:
            return _json_error(
                "Document not found or your session has expired. Please upload the document again.",
                404,
            )

        try:
            chat_result = analysis_service.ask_question(
                doc=doc,
                question=question,
                language=language,
            )
            return jsonify(chat_result.model_dump())
        except GeminiServiceError as exc:
            return _json_error(exc.message, exc.status_code)

    @app.delete("/api/document/<document_id>")
    def delete_document(document_id: str) -> tuple[Response, int] | Response:
        cfg_err = _check_session_config()
        if cfg_err:
            return cfg_err
        sid = _get_or_create_session_id()
        try:
            deleted = store.delete_document(document_id, sid)
        except DocumentStoreError as exc:
            return _json_error(str(exc), 503)
        if not deleted:
            return _json_error("Document not found or already deleted.", 404)
        return jsonify({"deleted": True, "document_id": document_id})

    @app.post("/api/compare")
    def compare_documents() -> tuple[Response, int] | Response:
        limited = _check_rate_limit()
        if limited:
            return limited

        _get_or_create_session_id()
        language = _validate_language(request.form.get("language"))
        use_sample_compare = _parse_bool(request.form.get("use_sample_comparison"))

        try:
            if use_sample_compare:
                v1_path = os.path.join(app.config["SAMPLES_DIR"], "sample_rental_agreement.pdf")
                v2_path = os.path.join(app.config["SAMPLES_DIR"], "sample_rental_agreement_v2.pdf")
                if not (os.path.isfile(v1_path) and os.path.isfile(v2_path)):
                    return _json_error("Sample comparison files are not available.", 404)
                with open(v1_path, "rb") as f1, open(v2_path, "rb") as f2:
                    old_bytes, new_bytes = f1.read(), f2.read()
                old_parsed = parse_uploaded_files(
                    files=[("sample_rental_agreement.pdf", "application/pdf", old_bytes)],
                    max_total_bytes=app.config["MAX_CONTENT_LENGTH"],
                    max_pdf_pages=app.config["MAX_PDF_PAGES"],
                )
                new_parsed = parse_uploaded_files(
                    files=[("sample_rental_agreement_v2.pdf", "application/pdf", new_bytes)],
                    max_total_bytes=app.config["MAX_CONTENT_LENGTH"],
                    max_pdf_pages=app.config["MAX_PDF_PAGES"],
                )
            else:
                old_file = request.files.get("old_file")
                new_file = request.files.get("new_file")
                if not old_file or not new_file:
                    return _json_error(
                        "Please upload both the earlier document and the revised document.",
                        400,
                    )
                old_bytes = old_file.read()
                new_bytes = new_file.read()
                if len(old_bytes) + len(new_bytes) > app.config["MAX_CONTENT_LENGTH"]:
                    max_mb = app.config["MAX_UPLOAD_MB"]
                    return _json_error(
                        f"Combined size of both documents exceeds the {max_mb} MB limit.",
                        413,
                    )
                old_parsed = parse_uploaded_files(
                    files=[(old_file.filename or "earlier.pdf", old_file.mimetype or "", old_bytes)],
                    max_total_bytes=app.config["MAX_CONTENT_LENGTH"],
                    max_pdf_pages=app.config["MAX_PDF_PAGES"],
                )
                new_parsed = parse_uploaded_files(
                    files=[(new_file.filename or "revised.pdf", new_file.mimetype or "", new_bytes)],
                    max_total_bytes=app.config["MAX_CONTENT_LENGTH"],
                    max_pdf_pages=app.config["MAX_PDF_PAGES"],
                )

            comparison = analysis_service.compare_versions(
                old_parsed=old_parsed,
                new_parsed=new_parsed,
                language=language,
            )
            return jsonify(comparison.model_dump())

        except DocumentValidationError as exc:
            return _json_error(str(exc), 400)
        except GeminiServiceError as exc:
            return _json_error(exc.message, exc.status_code)

    @app.post("/api/calendar")
    def export_calendar() -> tuple[Response, int] | Response:
        body = request.get_json(silent=True) or {}
        title = (body.get("title") or "").strip()
        deadline = (body.get("deadline") or "").strip()
        description = (body.get("description") or "").strip()
        confirmed = _parse_bool(body.get("confirmed"))

        if not title or not deadline:
            return _json_error("Both title and deadline are required.", 400)

        try:
            ics_content = generate_ics_event(
                title=title,
                deadline_str=deadline,
                description=description,
                confirmed=confirmed,
            )
            return Response(
                ics_content,
                status=200,
                mimetype="text/calendar; charset=utf-8",
                headers={
                    "Content-Disposition": 'attachment; filename="samjho-deadline.ics"'
                },
            )
        except CalendarExportError as exc:
            return _json_error(str(exc), 400)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=Config.DEBUG)
