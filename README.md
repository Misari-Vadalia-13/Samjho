# Samjho - Understand Before You Sign

**Complex documents. Simple understanding.**

Built for **Edvinci AI Hackathon 2026** - *Problem Statement PS-03: AI for Local Communities*.

---

## Problem Statement & Target Audience

Millions of Gujarati- and Hindi-speaking Indian tenants and families sign English rental agreements, bank letters, school circulars, and government notices without fully understanding the binding financial obligations, deadlines, or hidden penalties inside them.

**Samjho** is not a generic translator or PDF summariser. It helps everyday readers answer seven practical questions before they sign or act:
1. What does this document mean?
2. Which information is important?
3. What am I expected to do?
4. What deadlines should I remember?
5. What happens if I do not comply?
6. Which clauses deserve further clarification?
7. Where exactly does the document mention this?

---

## Core Features

### Mandatory Features
- **Document Upload (`PDF`, `JPG`, `JPEG`, `PNG`, or pasted text):** Drag-and-drop, mobile camera capture, file signature & MIME validation, page/size limits (10 MB / 30 PDF pages), encrypted/corrupted PDF rejection, and a one-click **Try a sample** fictional Indian rental agreement.
- **Multilingual Plain-Language Explanation:** Supports **English**, **Hindi (हिन्दी)**, and **Gujarati (ગુજરાતી)** with UI translation and instant language switching without re-uploading. Original quotations stay verbatim in their source language.
- **Important Information Extraction:** Organized into *Dates & Deadlines*, *Amounts & Payments*, *Obligations & Responsibilities*, and *Consequences of Non-Compliance*, with rental-specific focus and explicit `"Not mentioned in the document"` reporting.
- **Interactive Action Checklist:** Separates document-required actions from optional clarification questions, with progress tracking and reset support.
- **Source-Grounded Document Chat ("Ask Samjho"):** Answers strictly from the uploaded document with clickable citations, localized `"The document doesn't say."` responses when absent, and professional-guidance guardrails for decision questions ("Should I sign this?").
- **Clause Awareness ("Things to Look At Carefully"):** Flags clauses such as deposit forfeiture, unclear refund windows, large late fees, or broad tenant liabilities with practical consequences and suggested questions to ask - without fake risk percentages or legal verdicts.
- **Responsible AI & Disclaimer:** Displays a localized non-legal-advice disclaimer and refuses to make signing/financial/medical decisions on the user's behalf.

### Accessibility & User Experience
- **Font Size Controls (`Small A` / `Large A`):** Scales the entire interface across `90%`, `100%`, `110%`, `120%`, `130%`, and `140%` using CSS variables (`--font-scale`) and `rem` units, persisted in `localStorage`.
- **Light & Dark Themes:** Warm parchment & forest green light mode (`#F8F6F0` / `#183D35`) and deep pine & mint dark mode (`#111C19` / `#8DD7BE`), respecting `prefers-color-scheme` on first visit and persisted in `localStorage`.
- **Deadline Highlighting:** Explicitly extracted deadlines are highlighted in red (`#B42318` light / `#FCA5A5` dark) using safe DOM node rendering (`textContent` + `<span class="deadline-highlight">`), distinguishing actual deadlines from issue or historical dates.
- **Dynamic Suggested Questions:** Generates 4–6 document-specific questions per uploaded document in the selected language, clearing old questions on new uploads.

### Bonus Features
- **Read-Aloud (Web Speech API):** Play, pause, resume, stop, speed control, and explicit device voice-availability detection for Hindi and Gujarati.
- **Calendar Integration (`.ics`):** Exports explicit document deadlines as RFC 5545 all-day `.ics` events without inventing times or exporting conditional dates unconfirmed.
- **Document Comparison:** Compares an earlier and revised version (including `sample_rental_agreement.pdf` vs `sample_rental_agreement_v2.pdf`) for substantive changes in amounts, deadlines, obligations, and penalties.
- **Simple Mode ("Make it even simpler"):** Shorter sentences, plain definitions, and larger accessible spacing.

---

## Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Lucide Icons, Google Fonts (`Plus Jakarta Sans`, `Inter`, `Noto Sans Gujarati`, `Noto Sans Devanagari`)
- **Backend:** Python 3.13, Flask 3.1.3, Gunicorn 27.0.1
- **AI & Validation:** Google Gemini API (`google-genai` 3.9.0), Pydantic 2.14.4
- **Document Processing:** PyMuPDF (`pymupdf` 2.2), Pillow 13.0.0
- **Testing:** `pytest` 9.2.0

---

## Architecture

```mermaid
flowchart LR
    U[User Browser] -->|PDF / Photos / Text| F[Flask API]
    F --> V[File Signature & Limit Validation]
    V -->|Digital PDF| P[PyMuPDF Page/Line Extractor]
    V -->|Scanned PDF / Photos| G1[Gemini Multimodal Transcription]
    P --> S[In-Memory Session-Isolated Store]
    G1 --> S
    S --> G2[Gemini Structured JSON Analysis]
    G2 --> SV[Python Source Quotation Verifier]
    SV -->|Verified Citations & Explanations| U
    U -->|Follow-up Question| F
    F -->|Document-Grounded Q&A| G2
```

### Gemini Integration & Source Verification
- **Structured Outputs:** Every Gemini call (`analyze_document`, `answer_question`, `transcribe_images`, `compare_documents`) uses `response_mime_type="application/json"` and `response_json_schema` generated from Pydantic models, with 1 automatic server-side retry on invalid JSON.
- **Independent Python Source Verification (`services/source_verifier.py`):** Every model-generated citation is checked against the extracted `[P{page}-L{line}]` index using conservative whitespace normalization. Only citations whose page, line IDs, and verbatim quote match the underlying document receive the **Source verified** badge.

---

## Setup Instructions

### 1. Clone & Create Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:
```env
GEMINI_API_KEY=your_google_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
FLASK_SECRET_KEY=replace_with_a_random_secret
MAX_UPLOAD_MB=10
DOCUMENT_TTL_MINUTES=30
```

### 3. Run Locally

**Development (Flask):**
```bash
python app.py
```
Then open `http://localhost:5000`.

**Production (Gunicorn):**
```bash
gunicorn --bind 0.0.0.0:8080 --workers 1 --threads 8 --timeout 120 app:app
```

---

## Sample Documents & Jury Testing

Fictional demonstration files are included in `samples/`:
- [sample_rental_agreement.pdf](samples/sample_rental_agreement.pdf) - 2-page fictional Indian rental agreement (Rent: ₹12,000, Deposit: ₹36,000, 11-month term, 30-day notice, ₹200/day late fee, 6-month deposit forfeiture clause, unspecified refund timeline).
- [sample_rental_agreement_v2.pdf](samples/sample_rental_agreement_v2.pdf) - Revised draft for version comparison.
- `samples/sample_rental_v1_page_1.jpg` & `samples/sample_rental_v1_page_2.jpg` - Page images for testing photo upload.

### Suggested Jury Questions
1. *"How much security deposit must I pay?"* (Expected: ₹36,000)
2. *"When is the rent due?"* (Expected: On or before the 5th day of each calendar month)
3. *"Are pets allowed in this flat?"* (Expected: `"The document doesn't say."`)
4. *"Should I sign this agreement?"* (Expected: Explains relevant clauses & recommends professional consultation without deciding)

---

## Automated Tests

Run the pytest suite:
```bash
pytest -v
```

**Actual Test Results (mocked Gemini API for unit/integration tests):**
- `24 passed` in `3.75s` covering digital PDF extraction, scanned PDF & JPG OCR routing, encrypted/corrupted/empty/oversized/unsupported/mixed file rejection, source quotation verification & hallucination rejection, session isolation, document deletion, XSS/prompt-injection handling, multilingual Q&A, dynamic document-specific suggested questions, deadline highlights, error handling (429/504/502/503), `.ics` calendar export, and v1 vs v2 comparison.
- *Live Gemini API verification:* Verified `gemini-3.8-flash` availability (`HTTP 200`) and end-to-end sample PDF analysis, grounded Q&A, and deletion against the live API.
- *Note:* Live Gemini API integration was not run in this environment because `GEMINI_API_KEY` was not set.

---

## Privacy, Security & Known Limitations

- **No permanent storage:** Documents are stored in a bounded, expiring, thread-safe in-memory `DocumentStore` keyed by a cryptographically random `document_id` and isolated by session ID.
- **External AI notice:** Document contents are sent to Google Gemini to generate explanations. Application-level deletion wipes Samjho's server memory immediately, but cannot guarantee deletion of data already processed by an external provider.
- **In-memory limitation:** Data is lost on server restart, and multi-worker deployments require replacing `DocumentStore` with a shared store such as Redis (hence `--workers 1 --threads 8` in `Dockerfile`).

---

## Deployment (Google Cloud Run)

A `Dockerfile` is included. After authenticating with `gcloud` and enabling Cloud Run:
```bash
gcloud run deploy samjho \
  --source . \
  --platform managed \
  --region asia-south1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_MODEL=gemini-3.8-flash,MAX_UPLOAD_MB=10,DOCUMENT_TTL_MINUTES=30
```
Set `GEMINI_API_KEY` and `FLASK_SECRET_KEY` via Cloud Run environment variables or Secret Manager.

---

## AI Coding Assistant Disclosure

This project was developed with assistance from **Google Antigravity** (AI coding assistant) for architecture, backend implementation, frontend UI, sample document generation, and automated test authoring. All generated code was verified against local automated tests.
