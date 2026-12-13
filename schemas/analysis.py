"""Pydantic schemas for Samjho document analysis, chat, transcription, and comparison."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# LLM Structured Output Schemas (sent to Gemini as response_json_schema)
# ---------------------------------------------------------------------------


class KeyFactOutput(BaseModel):
    """Single extracted fact from the document."""

    category: Literal[
        "dates_deadlines",
        "amounts_payments",
        "obligations_responsibilities",
        "consequences_non_compliance",
    ]
    label: str = Field(..., min_length=1)
    original_value: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    page: int = Field(..., ge=1)
    line_ids: list[str] = Field(default_factory=list)
    quote: str = Field(default="")


class ChecklistItemOutput(BaseModel):
    """Single actionable task derived from the document."""

    action: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    deadline: Optional[str] = None
    action_type: Literal["required", "optional_clarification"]
    page: int = Field(..., ge=1)
    line_ids: list[str] = Field(default_factory=list)
    quote: str = Field(default="")


class ConcernItemOutput(BaseModel):
    """Single clause worth reviewing carefully."""

    title: str = Field(..., min_length=1)
    category: Literal[
        "needs_clarification",
        "important_obligation",
        "potential_concern",
    ]
    reason: str = Field(..., min_length=1)
    possible_consequence: str = Field(..., min_length=1)
    question_to_ask: str = Field(..., min_length=1)
    page: int = Field(..., ge=1)
    line_ids: list[str] = Field(default_factory=list)
    quote: str = Field(default="")


class AnalysisModelOutput(BaseModel):
    """Structured JSON schema expected from Gemini for document analysis."""

    document_type: str = Field(..., min_length=1)
    language: Literal["en", "hi", "gu"]
    summary: str = Field(..., min_length=1)
    key_facts: list[KeyFactOutput] = Field(default_factory=list)
    checklist: list[ChecklistItemOutput] = Field(default_factory=list)
    concerns: list[ConcernItemOutput] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    extraction_warnings: list[str] = Field(default_factory=list)
    suggested_questions: list[str] = Field(default_factory=list)
    deadlines_to_highlight: list[str] = Field(default_factory=list)
    disclaimer: str = Field(..., min_length=1)


class ChatCitationOutput(BaseModel):
    """Source citation for a chat answer."""

    page: int = Field(..., ge=1)
    line_ids: list[str] = Field(default_factory=list)
    quote: str = Field(default="")


class ChatModelOutput(BaseModel):
    """Structured JSON schema expected from Gemini for document Q&A."""

    answer: str = Field(..., min_length=1)
    found_in_document: bool
    citations: list[ChatCitationOutput] = Field(default_factory=list)
    deadlines_to_highlight: list[str] = Field(default_factory=list)
    is_decision_request: bool = False
    professional_guidance_note: Optional[str] = None


class TranscribedPage(BaseModel):
    """Single page of transcribed text from an image or scanned PDF."""

    page: int = Field(..., ge=1)
    lines: list[str] = Field(default_factory=list)
    quality_sufficient: bool = True
    warnings: list[str] = Field(default_factory=list)


class TranscriptionModelOutput(BaseModel):
    """Structured JSON schema expected from Gemini for OCR / transcription."""

    pages: list[TranscribedPage] = Field(default_factory=list)


class ComparisonChangeOutput(BaseModel):
    """Substantive change between an earlier and revised document."""

    change_type: Literal[
        "added",
        "removed",
        "modified_amount",
        "changed_deadline",
        "changed_obligation",
        "changed_penalty",
        "other_substantive",
    ]
    title: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    old_page: Optional[int] = Field(default=None, ge=1)
    old_line_ids: list[str] = Field(default_factory=list)
    old_quote: Optional[str] = None
    new_page: Optional[int] = Field(default=None, ge=1)
    new_line_ids: list[str] = Field(default_factory=list)
    new_quote: Optional[str] = None


class ComparisonModelOutput(BaseModel):
    """Structured JSON schema expected from Gemini for document comparison."""

    summary: str = Field(..., min_length=1)
    changes: list[ComparisonChangeOutput] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Server-Verified Enriched Schemas (returned to the frontend)
# ---------------------------------------------------------------------------


class KeyFact(KeyFactOutput):
    verified: bool = False
    verification_note: Optional[str] = None


class ChecklistItem(ChecklistItemOutput):
    id: str = ""
    verified: bool = False
    verification_note: Optional[str] = None


class ConcernItem(ConcernItemOutput):
    verified: bool = False
    verification_note: Optional[str] = None


class AnalysisResult(BaseModel):
    document_type: str
    language: Literal["en", "hi", "gu"]
    simple_mode: bool = False
    is_machine_transcribed: bool = False
    summary: str
    key_facts: list[KeyFact] = Field(default_factory=list)
    checklist: list[ChecklistItem] = Field(default_factory=list)
    concerns: list[ConcernItem] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    extraction_warnings: list[str] = Field(default_factory=list)
    suggested_questions: list[str] = Field(default_factory=list)
    deadlines_to_highlight: list[str] = Field(default_factory=list)
    disclaimer: str


class ChatCitation(ChatCitationOutput):
    verified: bool = False
    verification_note: Optional[str] = None


class ChatResult(BaseModel):
    answer: str
    found_in_document: bool
    citations: list[ChatCitation] = Field(default_factory=list)
    deadlines_to_highlight: list[str] = Field(default_factory=list)
    is_decision_request: bool = False
    professional_guidance_note: Optional[str] = None
    is_machine_transcribed: bool = False


class ComparisonChange(ComparisonChangeOutput):
    old_verified: bool = False
    new_verified: bool = False


class ComparisonResult(BaseModel):
    summary: str
    language: Literal["en", "hi", "gu"]
    changes: list[ComparisonChange] = Field(default_factory=list)
    old_filename: str = ""
    new_filename: str = ""
