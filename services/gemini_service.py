"""Google Gemini API integration using the official google-genai Python SDK."""

from __future__ import annotations

import logging
import random
import re
import time
from typing import Any, Type, TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from prompts.analysis import (
    ANALYSIS_SYSTEM_PROMPT,
    TRANSCRIPTION_SYSTEM_PROMPT,
    build_analysis_prompt,
    build_transcription_prompt,
)
from prompts.comparison import COMPARISON_SYSTEM_PROMPT, build_comparison_prompt
from prompts.document_chat import CHAT_SYSTEM_PROMPT, build_chat_prompt
from prompts.simplification import SIMPLIFICATION_SYSTEM_PROMPT, build_simplification_prompt
from prompts.translation import TRANSLATION_SYSTEM_PROMPT, build_translation_prompt
from schemas.analysis import (
    AnalysisModelOutput,
    ChatModelOutput,
    ComparisonModelOutput,
    TranscriptionModelOutput,
)
from services.document_parser import ImagePagePayload

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class GeminiServiceError(Exception):
    """Safe, user-facing error for Gemini API failures."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


_RETRY_DELAY_RE = re.compile(r"retry in\s+(?:(\d+)m)?(\d+(?:\.\d+)?)s", re.IGNORECASE)


def _extract_retry_delay_seconds(message: str) -> float | None:
    """Parse provider retry delay (e.g., 'Please retry in 35m38.4s' or '12.5s')."""
    m = _RETRY_DELAY_RE.search(message or "")
    if not m:
        return None
    mins = int(m.group(1) or 0)
    secs = float(m.group(2) or 0)
    return mins * 60.0 + secs


def _is_daily_quota_error(message: str) -> bool:
    """Detect exhausted daily quota vs temporary per-minute rate limit."""
    lower = (message or "").lower()
    if any(
        hint in lower
        for hint in (
            "per day",
            "requests per day",
            "daily",
            "free_tier_requests",
            "limit: 0",
        )
    ):
        return True
    delay = _extract_retry_delay_seconds(message or "")
    return delay is not None and delay > 120.0


class GeminiService:
    """Wrapper around google-genai Client for structured multimodal document tasks."""

    def __init__(self, api_key: str, model: str, timeout_seconds: int = 120) -> None:
        self._api_key = (api_key or "").strip()
        self._model = (model or "gemini-3.5-flash-lite").strip()
        self._timeout_seconds = timeout_seconds
        self._client: genai.Client | None = None
        self._model_verified: bool | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key)

    @property
    def model_name(self) -> str:
        return self._model

    def _get_client(self) -> genai.Client:
        if not self._api_key:
            raise GeminiServiceError(
                "AI analysis is not configured yet. Please set GEMINI_API_KEY in the server environment.",
                status_code=503,
            )
        if self._client is None:
            self._client = genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(timeout=self._timeout_seconds * 1000),
            )
        return self._client

    def verify_model_available(self) -> tuple[bool, str]:
        """Check whether the configured Gemini model is accessible."""
        if not self.is_configured:
            return False, "GEMINI_API_KEY is not configured."
        if self._model_verified is True:
            return True, f"Model '{self._model}' is available."
        try:
            client = self._get_client()
            model_info = client.models.get(model=self._model)
            name = getattr(model_info, "name", self._model)
            self._model_verified = True
            return True, f"Model '{name}' is available."
        except genai_errors.APIError as exc:
            code = getattr(exc, "code", 502)
            if code in (401, 403):
                return False, "Gemini API key was rejected or lacks permission."
            if code == 404:
                return False, f"Configured Gemini model '{self._model}' was not found."
            return False, "Unable to reach Gemini API to verify model availability."
        except Exception:
            return False, "Unable to verify Gemini model availability."

    def _handle_api_error(self, exc: Exception) -> GeminiServiceError:
        if isinstance(exc, GeminiServiceError):
            return exc
        if isinstance(exc, genai_errors.APIError):
            code = getattr(exc, "code", None)
            logger.warning("Gemini APIError: code=%s type=%s", code, type(exc).__name__)
            if code == 400:
                return GeminiServiceError(
                    "The AI service could not process this request format. Please try again with a different file or shorter text.",
                    status_code=400,
                )
            if code == 429:
                msg_text = getattr(exc, "message", "") or str(exc)
                if _is_daily_quota_error(msg_text):
                    return GeminiServiceError(
                        f"Daily AI API quota for model '{self._model}' has been exhausted. "
                        "Please wait until your daily quota resets or check your Google AI Studio plan.",
                        status_code=429,
                    )
                return GeminiServiceError(
                    "The AI service is temporarily busy (rate limit reached). Please wait a few seconds and try again.",
                    status_code=429,
                )
            if code in (401, 403):
                return GeminiServiceError(
                    "AI service authentication failed. Please check the server's GEMINI_API_KEY.",
                    status_code=503,
                )
            if code == 404:
                return GeminiServiceError(
                    f"The configured AI model '{self._model}' is unavailable. Please check GEMINI_MODEL.",
                    status_code=503,
                )
            if code in (408, 504):
                return GeminiServiceError(
                    "The AI request timed out. Please try again with a smaller document or fewer pages.",
                    status_code=504,
                )
            if code in (500, 502, 503):
                return GeminiServiceError(
                    "The AI service is temporarily unavailable. Please try again in a moment.",
                    status_code=503,
                )
            return GeminiServiceError(
                "The AI service returned an unexpected error. Please try again.",
                status_code=502,
            )
        err_name = type(exc).__name__.lower()
        logger.warning("Gemini unexpected exception: type=%s", type(exc).__name__)
        if "timeout" in err_name or "timed out" in str(exc).lower():
            return GeminiServiceError(
                "The AI request timed out. Please try again.",
                status_code=504,
            )
        if "connect" in err_name or "network" in err_name or "getaddrinfo" in str(exc).lower():
            return GeminiServiceError(
                "Could not reach the AI service due to a network error. Please check your connection and try again.",
                status_code=503,
            )
        return GeminiServiceError(
            "Could not complete AI analysis due to a temporary service error.",
            status_code=502,
        )

    @staticmethod
    def _strip_json_fences(raw_text: str) -> str:
        text = raw_text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return text

    def _generate_structured(
        self,
        system_instruction: str,
        contents: Any,
        schema_model: Type[T],
        temperature: float = 0.1,
    ) -> T:
        """Call Gemini with structured JSON output and retry once on transient or schema errors."""
        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_json_schema=schema_model.model_json_schema(),
            temperature=temperature,
        )

        last_error: Exception | None = None
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=self._model,
                    contents=contents,
                    config=config,
                )
                raw_text = self._strip_json_fences(response.text or "")
                if not raw_text:
                    raise ValueError("Empty structured response from model.")
                return schema_model.model_validate_json(raw_text)
            except (ValidationError, ValueError) as exc:
                last_error = exc
                logger.warning("Structured output validation failed on attempt %d", attempt + 1)
                continue
            except genai_errors.APIError as exc:
                code = getattr(exc, "code", None)
                msg_text = getattr(exc, "message", "") or str(exc)
                # Never retry permanent configuration errors or exhausted daily quotas
                if code == 429 and _is_daily_quota_error(msg_text):
                    raise self._handle_api_error(exc) from exc
                if attempt == 0 and code in (429, 500, 502, 503, 504):
                    parsed_delay = _extract_retry_delay_seconds(msg_text) if code == 429 else None
                    backoff = (
                        min(parsed_delay, 12.0)
                        if parsed_delay is not None
                        else (1.2 + random.uniform(0.1, 0.5))
                    )
                    logger.warning(
                        "Transient Gemini APIError code=%s on attempt 1; retrying in %.2fs",
                        code,
                        backoff,
                    )
                    time.sleep(backoff)
                    continue
                raise self._handle_api_error(exc) from exc
            except Exception as exc:
                err_name = type(exc).__name__.lower()
                if attempt == 0 and ("timeout" in err_name or "connect" in err_name):
                    backoff = 1.2 + random.uniform(0.1, 0.5)
                    logger.warning(
                        "Transient Gemini transport error on attempt 1; retrying in %.2fs",
                        backoff,
                    )
                    time.sleep(backoff)
                    continue
                raise self._handle_api_error(exc) from exc

        raise GeminiServiceError(
            "The AI returned an invalid response format after retrying. Please try again.",
            status_code=502,
        ) from last_error

    def transcribe_images(self, image_payloads: list[ImagePagePayload]) -> TranscriptionModelOutput:
        """Transcribe photographed or scanned document pages using Gemini multimodal."""
        parts: list[Any] = [
            types.Part.from_text(text=build_transcription_prompt(len(image_payloads)))
        ]
        for payload in image_payloads:
            parts.append(
                types.Part.from_bytes(
                    data=payload.image_bytes,
                    mime_type=payload.mime_type,
                )
            )
        return self._generate_structured(
            system_instruction=TRANSCRIPTION_SYSTEM_PROMPT,
            contents=parts,
            schema_model=TranscriptionModelOutput,
            temperature=0.0,
        )

    def analyze_document(
        self,
        document_text: str,
        language: str,
        simple_mode: bool = False,
    ) -> AnalysisModelOutput:
        """Analyze extracted document text and return structured explanation."""
        prompt = build_analysis_prompt(
            document_text=document_text,
            language=language,
            simple_mode=simple_mode,
        )
        return self._generate_structured(
            system_instruction=ANALYSIS_SYSTEM_PROMPT,
            contents=prompt,
            schema_model=AnalysisModelOutput,
            temperature=0.1,
        )

    def answer_question(
        self,
        document_text: str,
        question: str,
        language: str,
    ) -> ChatModelOutput:
        """Answer a user question grounded strictly in the document."""
        prompt = build_chat_prompt(
            document_text=document_text,
            question=question,
            language=language,
        )
        return self._generate_structured(
            system_instruction=CHAT_SYSTEM_PROMPT,
            contents=prompt,
            schema_model=ChatModelOutput,
            temperature=0.1,
        )

    def compare_documents(
        self,
        old_text: str,
        new_text: str,
        language: str,
    ) -> ComparisonModelOutput:
        """Compare an earlier and revised version of a document."""
        prompt = build_comparison_prompt(
            old_text=old_text,
            new_text=new_text,
            language=language,
        )
        return self._generate_structured(
            system_instruction=COMPARISON_SYSTEM_PROMPT,
            contents=prompt,
            schema_model=ComparisonModelOutput,
            temperature=0.1,
        )

    def translate_analysis(
        self,
        source_analysis: dict[str, Any],
        target_language: str,
        simple_mode: bool = False,
        correction_note: str | None = None,
    ) -> AnalysisModelOutput:
        """Translate an existing structured analysis into target_language in one call."""
        prompt = build_translation_prompt(
            source_analysis=source_analysis,
            target_language=target_language,
            simple_mode=simple_mode,
            correction_note=correction_note,
        )
        return self._generate_structured(
            system_instruction=TRANSLATION_SYSTEM_PROMPT,
            contents=prompt,
            schema_model=AnalysisModelOutput,
            temperature=0.1,
        )

    def simplify_analysis(
        self,
        source_analysis: dict[str, Any],
        target_language: str,
        correction_note: str | None = None,
    ) -> AnalysisModelOutput:
        """Rewrite an existing structured analysis into genuinely simpler everyday language."""
        prompt = build_simplification_prompt(
            source_analysis=source_analysis,
            target_language=target_language,
            correction_note=correction_note,
        )
        return self._generate_structured(
            system_instruction=SIMPLIFICATION_SYSTEM_PROMPT,
            contents=prompt,
            schema_model=AnalysisModelOutput,
            temperature=0.2,
        )
