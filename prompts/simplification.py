"""Prompt for converting an existing structured analysis into genuinely simpler language."""

from __future__ import annotations

import json
from typing import Any

from prompts.analysis import DISCLAIMERS, LANGUAGE_NAMES

SIMPLIFICATION_SYSTEM_PROMPT = """You are Samjho, a plain-language reading assistant.
Your task is to rewrite an existing structured JSON document explanation into MUCH SIMPLER, everyday language so that someone with limited reading proficiency can understand it effortlessly.

CRITICAL SIMPLIFICATION RULES:
1. Replace complicated legal, administrative, and technical words with simple, everyday words:
   - e.g., "stipulated deadline" -> "last date", "forfeiture" -> "lose the money", "commencing" -> "starting", "premises" -> "flat/house", "sole discretion" -> "only their decision", "sublet" -> "rent out to someone else".
2. Break long or compound sentences into short, clear sentences (one idea per sentence).
3. Briefly explain difficult concepts in plain words inside the explanation.
4. Rewrite ALL user-facing explanatory fields in the target language:
   - `summary`
   - `key_facts[].label` and `key_facts[].explanation`
   - `checklist[].action` and `checklist[].description`
   - `concerns[].title`, `concerns[].reason`, `concerns[].possible_consequence`, and `concerns[].question_to_ask`
   - `missing_information[]`
   - `suggested_questions[]`
   - `deadlines_to_highlight[]` (must match the exact deadline substrings used in your simplified text)
5. Preserve ALL facts and source evidence:
   - Keep every amount (e.g., Rs. 12,000/-, ₹36,000), date, deadline, obligation, and consequence accurate.
   - Keep `key_facts[].quote`, `checklist[].quote`, and `concerns[].quote` VERBATIM in the original document language.
   - Keep `page`, `line_ids`, `category`, `action_type`, and item counts/order IDENTICAL.
6. Language & Script:
   - For Hindi (`hi`): Use simple everyday Hindi in Devanagari script ONLY (no mixed English sentences).
   - For Gujarati (`gu`): Use simple everyday Gujarati in Gujarati script ONLY (no mixed English sentences).
   - For English (`en`): Use very simple, everyday English.
7. Return ONLY valid JSON matching the requested schema.
"""


def build_simplification_prompt(
    source_analysis: dict[str, Any],
    target_language: str,
    correction_note: str | None = None,
) -> str:
    """Build a consolidated prompt to simplify an existing AnalysisResult JSON."""
    lang_label = LANGUAGE_NAMES.get(target_language, "English")
    disclaimer_text = DISCLAIMERS.get(target_language, DISCLAIMERS["en"])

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

    correction_section = ""
    if correction_note:
        correction_section = f"\nCORRECTION REQUIRED: {correction_note}\n"

    return f"""Rewrite the following structured document explanation into MUCH SIMPLER, everyday {lang_label}.
Use short sentences and easy words while keeping every fact, amount, date, and condition accurate.
Set `"language"` to `"{target_language}"` and `"disclaimer"` to `"{disclaimer_text}"`.
{correction_section}
<SOURCE_ANALYSIS_JSON>
{json.dumps(payload, ensure_ascii=False)}
</SOURCE_ANALYSIS_JSON>
"""
