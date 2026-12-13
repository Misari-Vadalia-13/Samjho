"""Independent Python source-quotation verification for Samjho.

Ensures every model-generated quotation and page/line reference is grounded
in the actual extracted document text, using conservative whitespace
normalization only.
"""

from __future__ import annotations

import re
from typing import Iterable, Optional

from schemas.analysis import (
    AnalysisModelOutput,
    AnalysisResult,
    ChatCitation,
    ChatModelOutput,
    ChatResult,
    ChecklistItem,
    ComparisonChange,
    ComparisonModelOutput,
    ComparisonResult,
    ConcernItem,
    KeyFact,
)
from services.document_store import ExtractedPage

_WS_RE = re.compile(r"\s+")


def _normalize_ws(text: str) -> str:
    """Conservative whitespace normalization: collapse runs of whitespace to single space."""
    return _WS_RE.sub(" ", (text or "")).strip()


def _build_page_index(
    pages: list[ExtractedPage],
) -> tuple[dict[int, dict[str, str]], dict[int, str]]:
    """Build lookup maps: page_num -> {line_id: text} and page_num -> full page text."""
    line_map: dict[int, dict[str, str]] = {}
    page_text_map: dict[int, str] = {}
    for page in pages:
        lmap = {line.line_id: line.text for line in page.lines}
        line_map[page.page_number] = lmap
        page_text_map[page.page_number] = " ".join(line.text for line in page.lines)
    return line_map, page_text_map


def verify_citation(
    pages: list[ExtractedPage],
    page_num: Optional[int],
    line_ids: Iterable[str],
    quote: Optional[str],
) -> tuple[bool, Optional[str]]:
    """Verify a citation against extracted document pages.

    Checks:
    1. Page number exists.
    2. All referenced line_ids exist on that page (and at least one line_id is provided).
    3. Non-empty quote matches the text of the referenced lines (or page if lines span)
       after conservative whitespace normalization.
    """
    if not page_num or page_num < 1:
        return False, "Missing or invalid page number."

    line_map, page_text_map = _build_page_index(pages)
    if page_num not in line_map:
        return False, f"Page {page_num} does not exist in this document."

    norm_quote = _normalize_ws(quote or "")
    if not norm_quote:
        return False, "No verbatim source quotation was provided."

    ref_ids = [lid.strip() for lid in line_ids if lid and lid.strip()]
    if not ref_ids:
        return False, "No source line identifiers were provided."

    page_lines = line_map[page_num]
    missing_ids = [lid for lid in ref_ids if lid not in page_lines]
    if missing_ids:
        return False, f"Line identifier(s) {', '.join(missing_ids)} not found on page {page_num}."

    combined_lines = _normalize_ws(" ".join(page_lines[lid] for lid in ref_ids))
    if norm_quote in combined_lines:
        return True, None

    # Allow match across adjacent lines on the same page if the model cited the starting line
    full_page_norm = _normalize_ws(page_text_map[page_num])
    if norm_quote in full_page_norm and _normalize_ws(page_lines[ref_ids[0]])[:20] in norm_quote:
        return True, None

    return False, "Quotation does not match the cited lines in the document."


def verify_analysis_output(
    raw: AnalysisModelOutput,
    pages: list[ExtractedPage],
    simple_mode: bool = False,
    is_machine_transcribed: bool = False,
    extra_warnings: Optional[list[str]] = None,
) -> AnalysisResult:
    """Verify every citation in an AnalysisModelOutput and return an AnalysisResult."""
    verified_facts: list[KeyFact] = []
    for fact in raw.key_facts:
        ok, note = verify_citation(pages, fact.page, fact.line_ids, fact.quote)
        verified_facts.append(
            KeyFact(
                **fact.model_dump(),
                verified=ok,
                verification_note=note,
            )
        )

    verified_checklist: list[ChecklistItem] = []
    for idx, item in enumerate(raw.checklist, start=1):
        ok, note = verify_citation(pages, item.page, item.line_ids, item.quote)
        verified_checklist.append(
            ChecklistItem(
                **item.model_dump(),
                id=f"task-{idx}",
                verified=ok,
                verification_note=note,
            )
        )

    verified_concerns: list[ConcernItem] = []
    for concern in raw.concerns:
        ok, note = verify_citation(pages, concern.page, concern.line_ids, concern.quote)
        verified_concerns.append(
            ConcernItem(
                **concern.model_dump(),
                verified=ok,
                verification_note=note,
            )
        )

    warnings = list(raw.extraction_warnings)
    if extra_warnings:
        for w in extra_warnings:
            if w not in warnings:
                warnings.append(w)

    # Validate & deduplicate suggested questions (4-6 items, non-empty)
    cleaned_questions: list[str] = []
    seen_q: set[str] = set()
    for q in raw.suggested_questions:
        qt = (q or "").strip()
        if qt and qt.lower() not in seen_q:
            seen_q.add(qt.lower())
            cleaned_questions.append(qt)
        if len(cleaned_questions) >= 6:
            break

    # Validate & deduplicate deadline highlight strings
    cleaned_deadlines: list[str] = []
    seen_d: set[str] = set()
    for d in raw.deadlines_to_highlight:
        dt = (d or "").strip()
        if dt and len(dt) >= 3 and dt.lower() not in seen_d:
            seen_d.add(dt.lower())
            cleaned_deadlines.append(dt)

    return AnalysisResult(
        document_type=raw.document_type,
        language=raw.language,
        simple_mode=simple_mode,
        is_machine_transcribed=is_machine_transcribed,
        summary=raw.summary,
        key_facts=verified_facts,
        checklist=verified_checklist,
        concerns=verified_concerns,
        missing_information=list(raw.missing_information),
        extraction_warnings=warnings,
        suggested_questions=cleaned_questions,
        deadlines_to_highlight=cleaned_deadlines,
        disclaimer=raw.disclaimer,
    )


def verify_chat_output(
    raw: ChatModelOutput,
    pages: list[ExtractedPage],
    is_machine_transcribed: bool = False,
) -> ChatResult:
    """Verify every citation in a ChatModelOutput."""
    verified_citations: list[ChatCitation] = []
    for cit in raw.citations:
        ok, note = verify_citation(pages, cit.page, cit.line_ids, cit.quote)
        verified_citations.append(
            ChatCitation(
                **cit.model_dump(),
                verified=ok,
                verification_note=note,
            )
        )

    return ChatResult(
        answer=raw.answer,
        found_in_document=raw.found_in_document,
        citations=verified_citations,
        deadlines_to_highlight=[d.strip() for d in raw.deadlines_to_highlight if d and d.strip()],
        is_decision_request=raw.is_decision_request,
        professional_guidance_note=raw.professional_guidance_note,
        is_machine_transcribed=is_machine_transcribed,
    )


def verify_comparison_output(
    raw: ComparisonModelOutput,
    old_pages: list[ExtractedPage],
    new_pages: list[ExtractedPage],
    language: str,
    old_filename: str,
    new_filename: str,
) -> ComparisonResult:
    """Verify citations for both earlier and revised document versions."""
    verified_changes: list[ComparisonChange] = []
    for ch in raw.changes:
        old_ok = False
        if ch.old_quote and ch.old_page:
            old_ok, _ = verify_citation(old_pages, ch.old_page, ch.old_line_ids, ch.old_quote)

        new_ok = False
        if ch.new_quote and ch.new_page:
            new_ok, _ = verify_citation(new_pages, ch.new_page, ch.new_line_ids, ch.new_quote)

        verified_changes.append(
            ComparisonChange(
                **ch.model_dump(),
                old_verified=old_ok,
                new_verified=new_ok,
            )
        )

    return ComparisonResult(
        summary=raw.summary,
        language=language,  # type: ignore[arg-type]
        changes=verified_changes,
        old_filename=old_filename,
        new_filename=new_filename,
    )


_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_GUJARATI_RE = re.compile(r"[\u0A80-\u0AFF]")
_ASCII_WORD_RE = re.compile(r"[A-Za-z]{3,}")


def _needs_script_translation(text: str, target_language: str) -> bool:
    """Detect when Hindi or Gujarati text still contains untranslated English sentences."""
    cleaned = (text or "").strip()
    if not cleaned:
        return False
    if target_language == "hi":
        has_target = bool(_DEVANAGARI_RE.search(cleaned))
    elif target_language == "gu":
        has_target = bool(_GUJARATI_RE.search(cleaned))
    else:
        return False
    # If there are no target-script characters and multiple English words, it is untranslated
    ascii_words = _ASCII_WORD_RE.findall(cleaned)
    return (not has_target) and len(ascii_words) >= 3


def validate_translation_completeness(result: AnalysisResult, target_language: str) -> list[str]:
    """Return a list of field descriptions that appear untranslated in target_language."""
    if target_language not in ("hi", "gu"):
        return []

    untranslated: list[str] = []
    if _needs_script_translation(result.summary, target_language):
        untranslated.append("summary")
    for idx, fact in enumerate(result.key_facts):
        if _needs_script_translation(fact.explanation, target_language):
            untranslated.append(f"key_facts[{idx}].explanation")
    for idx, item in enumerate(result.checklist):
        if _needs_script_translation(item.description, target_language):
            untranslated.append(f"checklist[{idx}].description")
    for idx, concern in enumerate(result.concerns):
        if _needs_script_translation(concern.reason, target_language) or _needs_script_translation(
            concern.possible_consequence, target_language
        ):
            untranslated.append(f"concerns[{idx}]")
    for idx, q in enumerate(result.suggested_questions):
        if _needs_script_translation(q, target_language):
            untranslated.append(f"suggested_questions[{idx}]")
    return untranslated


def merge_translated_analysis(
    source_analysis: dict,
    translated: AnalysisModelOutput,
    target_language: str,
    simple_mode: bool,
    pages: list[ExtractedPage],
) -> AnalysisResult:
    """Merge translated explanatory text with verified source references from source_analysis."""
    src_facts = source_analysis.get("key_facts", [])
    merged_facts: list[KeyFact] = []
    for idx, tf in enumerate(translated.key_facts):
        sf = src_facts[idx] if idx < len(src_facts) else None
        if sf:
            merged_facts.append(
                KeyFact(
                    category=sf["category"],
                    label=tf.label,
                    original_value=sf["original_value"],
                    explanation=tf.explanation,
                    page=sf["page"],
                    line_ids=list(sf.get("line_ids", [])),
                    quote=sf.get("quote", ""),
                    verified=bool(sf.get("verified", False)),
                    verification_note=sf.get("verification_note"),
                )
            )
        else:
            ok, note = verify_citation(pages, tf.page, tf.line_ids, tf.quote)
            merged_facts.append(KeyFact(**tf.model_dump(), verified=ok, verification_note=note))

    src_checklist = source_analysis.get("checklist", [])
    merged_checklist: list[ChecklistItem] = []
    for idx, tc in enumerate(translated.checklist):
        sc = src_checklist[idx] if idx < len(src_checklist) else None
        if sc:
            merged_checklist.append(
                ChecklistItem(
                    id=sc.get("id", f"task-{idx + 1}"),
                    action=tc.action,
                    description=tc.description,
                    deadline=tc.deadline or sc.get("deadline"),
                    action_type=sc["action_type"],
                    page=sc["page"],
                    line_ids=list(sc.get("line_ids", [])),
                    quote=sc.get("quote", ""),
                    verified=bool(sc.get("verified", False)),
                    verification_note=sc.get("verification_note"),
                )
            )
        else:
            ok, note = verify_citation(pages, tc.page, tc.line_ids, tc.quote)
            merged_checklist.append(
                ChecklistItem(**tc.model_dump(), id=f"task-{idx + 1}", verified=ok, verification_note=note)
            )

    src_concerns = source_analysis.get("concerns", [])
    merged_concerns: list[ConcernItem] = []
    for idx, tcn in enumerate(translated.concerns):
        scn = src_concerns[idx] if idx < len(src_concerns) else None
        if scn:
            merged_concerns.append(
                ConcernItem(
                    title=tcn.title,
                    category=scn["category"],
                    reason=tcn.reason,
                    possible_consequence=tcn.possible_consequence,
                    question_to_ask=tcn.question_to_ask,
                    page=scn["page"],
                    line_ids=list(scn.get("line_ids", [])),
                    quote=scn.get("quote", ""),
                    verified=bool(scn.get("verified", False)),
                    verification_note=scn.get("verification_note"),
                )
            )
        else:
            ok, note = verify_citation(pages, tcn.page, tcn.line_ids, tcn.quote)
            merged_concerns.append(
                ConcernItem(**tcn.model_dump(), verified=ok, verification_note=note)
            )

    cleaned_questions: list[str] = []
    seen_q: set[str] = set()
    for q in translated.suggested_questions:
        qt = (q or "").strip()
        if qt and qt.lower() not in seen_q:
            seen_q.add(qt.lower())
            cleaned_questions.append(qt)
        if len(cleaned_questions) >= 6:
            break

    cleaned_deadlines: list[str] = []
    seen_d: set[str] = set()
    for d in translated.deadlines_to_highlight:
        dt = (d or "").strip()
        if dt and len(dt) >= 3 and dt.lower() not in seen_d:
            seen_d.add(dt.lower())
            cleaned_deadlines.append(dt)

    return AnalysisResult(
        document_type=translated.document_type,
        language=target_language,  # type: ignore[arg-type]
        simple_mode=simple_mode,
        is_machine_transcribed=bool(source_analysis.get("is_machine_transcribed", False)),
        summary=translated.summary,
        key_facts=merged_facts,
        checklist=merged_checklist,
        concerns=merged_concerns,
        missing_information=list(translated.missing_information),
        extraction_warnings=list(translated.extraction_warnings),
        suggested_questions=cleaned_questions,
        deadlines_to_highlight=cleaned_deadlines,
        disclaimer=translated.disclaimer,
    )
