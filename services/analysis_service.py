"""High-level orchestration for document transcription, analysis, Q&A, and comparison."""

from __future__ import annotations

from schemas.analysis import AnalysisResult, ChatResult, ComparisonResult
from services.document_parser import (
    DocumentValidationError,
    ParsedDocument,
    build_lines_for_page,
    format_pages_for_prompt,
)
from services.document_store import ExtractedPage, StoredDocument
from services.gemini_service import GeminiService, GeminiServiceError
from services.source_verifier import (
    merge_translated_analysis,
    validate_translation_completeness,
    verify_analysis_output,
    verify_chat_output,
    verify_comparison_output,
)


class AnalysisService:
    """Coordinates document preparation, Gemini calls, and source verification."""

    def __init__(self, gemini: GeminiService) -> None:
        self._gemini = gemini

    def prepare_document(self, parsed: ParsedDocument) -> tuple[list[ExtractedPage], str, bool, list[str]]:
        """Finalize text extraction, running Gemini OCR if the document is scanned/photographed."""
        warnings = list(parsed.extraction_warnings)
        if not parsed.needs_ocr:
            return parsed.pages, parsed.formatted_text, False, warnings

        transcription = self._gemini.transcribe_images(parsed.image_payloads)
        if not transcription.pages:
            raise DocumentValidationError(
                "Could not read any text from the uploaded image(s). Please upload a clearer photo."
            )

        pages_by_num = {p.page: p for p in transcription.pages}
        final_pages: list[ExtractedPage] = []
        total_readable_chars = 0
        insufficient_pages: list[int] = []

        for img_payload in parsed.image_payloads:
            pnum = img_payload.page_number
            tpage = pages_by_num.get(pnum)
            raw_lines = tpage.lines if tpage else []
            joined = "\n".join(raw_lines)
            lines = build_lines_for_page(pnum, joined)
            # Count readable characters excluding [unreadable] markers
            clean_chars = len("".join(joined.replace("[unreadable]", "").split()))
            total_readable_chars += clean_chars

            if tpage and not tpage.quality_sufficient:
                insufficient_pages.append(pnum)
            if tpage and tpage.warnings:
                for w in tpage.warnings:
                    if w not in warnings:
                        warnings.append(w)

            final_pages.append(
                ExtractedPage(
                    page_number=pnum,
                    lines=lines,
                    preview_data_url=img_payload.preview_data_url,
                )
            )

        if total_readable_chars < 20:
            raise DocumentValidationError(
                "The uploaded image(s) are too blurry or unreadable to analyze reliably. "
                "Please take a clearer, well-lit photo and try again."
            )

        if insufficient_pages:
            page_list = ", ".join(str(p) for p in insufficient_pages)
            warnings.append(
                f"Page(s) {page_list} had low image clarity; some words may be marked [unreadable]."
            )

        formatted_text = format_pages_for_prompt(final_pages)
        return final_pages, formatted_text, True, warnings

    def run_analysis(
        self,
        doc: StoredDocument,
        language: str,
        simple_mode: bool = False,
    ) -> AnalysisResult:
        """Analyze a stored document in the requested language and mode."""
        raw_output = self._gemini.analyze_document(
            document_text=doc.formatted_text,
            language=language,
            simple_mode=simple_mode,
        )
        return verify_analysis_output(
            raw=raw_output,
            pages=doc.pages,
            simple_mode=simple_mode,
            is_machine_transcribed=doc.is_machine_transcribed,
            extra_warnings=doc.extraction_warnings,
        )

    def translate_analysis(
        self,
        doc: StoredDocument,
        base_analysis: dict,
        target_language: str,
        simple_mode: bool = False,
    ) -> AnalysisResult:
        """Translate an existing structured analysis in one consolidated call and validate completeness."""
        raw_translated = self._gemini.translate_analysis(
            source_analysis=base_analysis,
            target_language=target_language,
            simple_mode=simple_mode,
        )
        result = merge_translated_analysis(
            source_analysis=base_analysis,
            translated=raw_translated,
            target_language=target_language,
            simple_mode=simple_mode,
            pages=doc.pages,
        )
        untranslated = validate_translation_completeness(result, target_language)
        if untranslated:
            correction = (
                f"The following fields were left untranslated and MUST be translated completely into "
                f"{target_language}: {', '.join(untranslated)}."
            )
            raw_retry = self._gemini.translate_analysis(
                source_analysis=base_analysis,
                target_language=target_language,
                simple_mode=simple_mode,
                correction_note=correction,
            )
            result = merge_translated_analysis(
                source_analysis=base_analysis,
                translated=raw_retry,
                target_language=target_language,
                simple_mode=simple_mode,
                pages=doc.pages,
            )
            still_untranslated = validate_translation_completeness(result, target_language)
            if still_untranslated:
                raise GeminiServiceError(
                    "Could not produce a complete translation in the selected language. Please try again.",
                    status_code=502,
                )
        return result

    def simplify_analysis(
        self,
        doc: StoredDocument,
        base_analysis: dict,
        target_language: str,
    ) -> AnalysisResult:
        """Simplify an existing structured analysis into everyday language in target_language."""
        raw_simplified = self._gemini.simplify_analysis(
            source_analysis=base_analysis,
            target_language=target_language,
        )
        result = merge_translated_analysis(
            source_analysis=base_analysis,
            translated=raw_simplified,
            target_language=target_language,
            simple_mode=True,
            pages=doc.pages,
        )
        untranslated = validate_translation_completeness(result, target_language)
        if untranslated:
            correction = (
                f"The following fields were left untranslated and MUST be written in simple "
                f"{target_language}: {', '.join(untranslated)}."
            )
            raw_retry = self._gemini.simplify_analysis(
                source_analysis=base_analysis,
                target_language=target_language,
                correction_note=correction,
            )
            result = merge_translated_analysis(
                source_analysis=base_analysis,
                translated=raw_retry,
                target_language=target_language,
                simple_mode=True,
                pages=doc.pages,
            )
            still_untranslated = validate_translation_completeness(result, target_language)
            if still_untranslated:
                raise GeminiServiceError(
                    "Could not produce a complete simplified explanation in the selected language. Please try again.",
                    status_code=502,
                )
        return result

    def ask_question(
        self,
        doc: StoredDocument,
        question: str,
        language: str,
    ) -> ChatResult:
        """Answer a user question strictly from the stored document."""
        raw_output = self._gemini.answer_question(
            document_text=doc.formatted_text,
            question=question,
            language=language,
        )
        return verify_chat_output(
            raw=raw_output,
            pages=doc.pages,
            is_machine_transcribed=doc.is_machine_transcribed,
        )

    def compare_versions(
        self,
        old_parsed: ParsedDocument,
        new_parsed: ParsedDocument,
        language: str,
    ) -> ComparisonResult:
        """Compare two parsed documents and verify citations for both."""
        old_pages, old_text, _, _ = self.prepare_document(old_parsed)
        new_pages, new_text, _, _ = self.prepare_document(new_parsed)
        raw_output = self._gemini.compare_documents(
            old_text=old_text,
            new_text=new_text,
            language=language,
        )
        return verify_comparison_output(
            raw=raw_output,
            old_pages=old_pages,
            new_pages=new_pages,
            language=language,
            old_filename=old_parsed.filename,
            new_filename=new_parsed.filename,
        )
