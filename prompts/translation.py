"""Prompt for consolidated, complete structured translation of an existing analysis."""

from __future__ import annotations

import json
from typing import Any

from prompts.analysis import DISCLAIMERS, LANGUAGE_NAMES

TRANSLATION_SYSTEM_PROMPT = """You are Samjho, a precise multilingual document-explanation translator.
Your task is to translate an existing structured JSON document analysis into the target language.

CRITICAL RULES:
1. Translate EVERY user-facing explanatory field completely and naturally into the target language:
   - `document_type`
   - `summary`
   - `key_facts[].label` and `key_facts[].explanation`
   - `checklist[].action` and `checklist[].description`
   - `concerns[].title`, `concerns[].reason`, `concerns[].possible_consequence`, and `concerns[].question_to_ask`
   - `missing_information[]`
   - `extraction_warnings[]`
   - `suggested_questions[]`
   - `deadlines_to_highlight[]` (translate relative/descriptive deadlines like "5th day of each month" into the target language as they appear in your translated text; keep exact calendar dates like "15 January 2026" or "15/01/2026" recognizable)
2. Language & Script Requirements:
   - For Hindi (`hi`): Use natural, everyday Hindi in Devanagari script ONLY. Do NOT use Romanised Hindi or leave English sentences untranslated.
   - For Gujarati (`gu`): Use natural, everyday Gujarati in Gujarati script ONLY. Do NOT use Romanised Gujarati or leave English sentences untranslated.
   - For English (`en`): Use clear, everyday English.
3. Preserve Factual & Source Integrity:
   - Keep `key_facts[].quote`, `checklist[].quote`, and `concerns[].quote` VERBATIM in the original document language (do NOT translate quotes).
   - Keep `page`, `line_ids`, `category`, `action_type`, and item order/counts IDENTICAL to the input.
   - Keep exact numbers, currency amounts (e.g., Rs. 12,000/-, ₹36,000), and proper names accurate.
4. Never invent, omit, or alter the meaning of any clause or fact.
5. Return ONLY valid JSON matching the requested schema.
"""


def build_translation_prompt(
    source_analysis: dict[str, Any],
    target_language: str,
    simple_mode: bool = False,
    correction_note: str | None = None,
) -> str:
    """Build a consolidated prompt to translate an existing AnalysisResult JSON."""
    lang_label = LANGUAGE_NAMES.get(target_language, "English")
    disclaimer_text = DISCLAIMERS.get(target_language, DISCLAIMERS["en"])

    # Send only the fields Gemini needs to translate/preserve
    payload = {
        "document_type": source_analysis.get("document_type", ""),
        "summary": source_analysis.get("summary", ""),
        "key_facts": [
            {
                "category": f.get("category"),
                "label": f.get("label"),
                "original_value": f.get("original_value"),
                "explanation": f.get("explanation"),
                "page": f.get("page"),
                "line_ids": f.get("line_ids", []),
                "quote": f.get("quote", ""),
            }
            for f in source_analysis.get("key_facts", [])
        ],
        "checklist": [
            {
                "action": c.get("action"),
                "description": c.get("description"),
                "deadline": c.get("deadline"),
                "action_type": c.get("action_type"),
                "page": c.get("page"),
                "line_ids": c.get("line_ids", []),
                "quote": c.get("quote", ""),
            }
            for c in source_analysis.get("checklist", [])
        ],
        "concerns": [
            {
                "title": cn.get("title"),
                "category": cn.get("category"),
                "reason": cn.get("reason"),
                "possible_consequence": cn.get("possible_consequence"),
                "question_to_ask": cn.get("question_to_ask"),
                "page": cn.get("page"),
                "line_ids": cn.get("line_ids", []),
                "quote": cn.get("quote", ""),
            }
            for cn in source_analysis.get("concerns", [])
        ],
        "missing_information": source_analysis.get("missing_information", []),
        "extraction_warnings": source_analysis.get("extraction_warnings", []),
        "suggested_questions": source_analysis.get("suggested_questions", []),
        "deadlines_to_highlight": source_analysis.get("deadlines_to_highlight", []),
    }

    simple_note = ""
    if simple_mode:
        simple_note = (
            "\nSIMPLE MODE IS ENABLED: Use very short sentences, explain difficult words simply, "
            "and present one idea at a time while keeping all amounts, dates, and conditions intact.\n"
        )

    correction_section = ""
    if correction_note:
        correction_section = f"\nCORRECTION REQUIRED: {correction_note}\n"

    return f"""Translate the following structured document analysis into {lang_label}.
Set `"language"` to `"{target_language}"` and `"disclaimer"` to `"{disclaimer_text}"`.
Translate ALL explanatory text completely into {lang_label}; do NOT leave English sentences in `{target_language}` output (except verbatim `quote` fields and proper names).
{simple_note}{correction_section}
<SOURCE_ANALYSIS_JSON>
{json.dumps(payload, ensure_ascii=False)}
</SOURCE_ANALYSIS_JSON>
"""
