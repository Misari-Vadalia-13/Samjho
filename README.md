<div align="center">

<img src="docs/assets/samjho-logo.svg" alt="Samjho Logo" width="110" />

# Samjho.

### Complex documents. Simple understanding.
*Because understanding shouldn't be a privilege.*

A multilingual, source-grounded AI assistant that transforms complex official documents into clear, actionable explanations in **English**, **Hindi (हिन्दी)**, and **Gujarati (ગુજરાતી)**.

[Features](#-feature-showcase) · [Screenshots](#-product-showcase) · [How It Works](#-how-samjho-works) · [Architecture](#-architecture) · [Getting Started](#-getting-started) · [Hackathon](#-hackathon-submission)

<br />

![Python](https://img.shields.io/badge/Python-3.13-183D35?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.3-287D72?style=for-the-badge&logo=flask&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google%20Gemini-google--genai-183D35?style=for-the-badge&logo=googlegemini&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-2.2-287D72?style=for-the-badge)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-Vanilla-E9B85B?style=for-the-badge&logo=javascript&logoColor=183D35)

![Languages](https://img.shields.io/badge/Languages-English%20%7C%20%E0%A4%B9%E0%A4%BF%E0%A4%A8%E0%A5%8D%E0%A4%A6%E0%A5%80%20%7C%20%E0%AA%97%E0%AB%81%E0%AA%9C%E0%AA%B0%E0%AA%BE%E0%AA%A4%E0%AB%80-287D72?style=flat-square)
![Edvinci AI Hackathon 2026](https://img.shields.io/badge/Edvinci%20AI%20Hackathon-2026-183D35?style=flat-square)
![Problem Statement](https://img.shields.io/badge/PS--03-AI%20for%20Local%20Communities-C87961?style=flat-square)
![Built with Google Antigravity](https://img.shields.io/badge/Built%20with-Google%20Antigravity-287D72?style=flat-square)

</div>

<br />

![Samjho Landing Page](docs/screenshots/01-landing-page.png)

---

## 🎯 Why Samjho Exists

Every day, Indian tenants, families, students, and senior citizens sign **rental agreements**, receive **government notices**, read **bank letters**, or review **college circulars** written in dense legal or bureaucratic English.

When someone cannot clearly read the fine print in their own language, small misunderstandings carry real-world consequences:
- **Missed deadlines** that trigger late fees or loss of eligibility.
- **Unnoticed forfeiture clauses** that put a ₹36,000 security deposit at risk.
- **Unclear repair or notice obligations** that lead to avoidable disputes.

Built for **Edvinci AI Hackathon 2026 (PS-03 — AI for Local Communities)**, **Samjho** bridges this gap—prioritising everyday clarity, verifiable source citations, and responsible AI guardrails over generic translation.

---

## ✨ Feature Showcase

### Implemented Features

| Feature | Description |
| :--- | :--- |
| 📄 **PDF & Photo Analysis** | Upload digital PDFs (up to 30 pages), JPG/JPEG/PNG page photographs, mobile camera captures, or pasted text, with magic-byte, MIME, encryption, and size validation. |
| 🌐 **Multilingual Explanations** | Full explanations, headings, checklists, warnings, and suggested questions in **English**, **Hindi (Devanagari)**, and **Gujarati (Gujarati script)** while keeping original quotes verbatim. |
| 📅 **Red Deadline Highlighting** | Explicitly extracted deadlines and due dates are highlighted in red (`#B42318` light / `#FCA5A5` dark) using safe DOM rendering—separate from ordinary or issue dates—with `.ics` calendar export. |
| 💰 **Payments & Obligations** | Organises key facts into *Important Deadlines*, *Payments and Amounts*, *Your Responsibilities*, and *Consequences*, explicitly flagging missing details. |
| ✅ **Interactive Action Checklist** | Separates document-required tasks from optional clarification questions, tracks completion progress, and preserves state across language switches. |
| 💬 **Ask Samjho (Grounded Q&A)** | Generates 4–6 document-specific suggested questions and answers strictly from the uploaded text—returning a localized *"The document doesn't say."* when absent. |
| 🔍 **Independent Source Verification** | Every citation is verified in Python against extracted `[P{page}-L{line}]` lines before receiving the **Source verified** badge; clicking any citation opens and highlights the exact line. |
| 🔊 **Read-Aloud Assistance** | Browser Web Speech API player with Play, Pause, Resume, Stop, speed control (`0.75x`–`1.5x`), animated waveform, and explicit voice-availability checks for `hi-IN` and `gu-IN`. |
| 🔠 **Accessibility Controls** | `Small A` / `Large A` font scaling (`90%`–`140%`), **Simple Mode** (*"Make it even simpler"*), keyboard navigation, and `localStorage` preference persistence. |
| 🌙 **Light & Dark Themes** | Warm parchment & forest green light mode and deep pine & mint dark mode, respecting `prefers-color-scheme` on first visit. |
| 📑 **Document Comparison** | Compares an earlier and revised version of a document to surface substantive changes in rent, deposits, deadlines, obligations, and penalties. |
| ⚡ **Cached Language Switching** | Consolidated structured translation with session-scoped server & browser memory caching so previously viewed languages switch in milliseconds without re-analysing the PDF. |
| 🔒 **Temporary Session Processing** | No accounts, no permanent document storage, session-isolated in-memory store with TTL expiry, and a one-click **Delete my document and start over** button. |

### Planned Improvements
- Shared store backend (e.g., Redis) for multi-worker horizontal scaling.
- Additional regional Indian languages (Marathi, Tamil, Bengali) and downloadable PDF summary exports.

---

## 📸 Product Showcase

<div align="center">
  <img src="docs/assets/samjho-demo.gif" alt="Samjho product walkthrough showing landing page, upload, English and Gujarati analysis, and dark mode" width="900" />
  <br />
  <sub><em>End-to-end walkthrough: landing page → upload → English analysis with red deadlines → Gujarati translation → Dark mode.</em></sub>
</div>

<br />

### Interface & Multilingual Gallery

| Light Mode (At a Glance & Deadlines) | Dark Mode |
| :---: | :---: |
| ![Samjho English analysis in light mode with red deadline highlights](docs/screenshots/03-analysis-english.png) | ![Samjho English analysis in dark mode](docs/screenshots/09-dark-mode.png) |
| *Full-width explanation with red-highlighted deadlines and `.ics` export.* | *Deep pine & mint dark theme preserving contrast and deadline visibility.* |

| Gujarati Explanation (ગુજરાતી) | Hindi Explanation (हिन्दी) |
| :---: | :---: |
| ![Samjho Gujarati explanation](docs/screenshots/07-gujarati-explanation.png) | ![Samjho Hindi explanation](docs/screenshots/08-hindi-explanation.png) |
| *Complete Gujarati explanation with verbatim source quotes preserved.* | *Complete Hindi explanation in Devanagari script.* |

| Action Checklist & Clause Warnings | Ask Samjho (Document-Grounded Q&A) |
| :---: | :---: |
| ![Interactive action checklist and worth a closer look clauses](docs/screenshots/04-checklist-and-concerns.png) | ![Ask Samjho dynamic suggested questions and grounded answer](docs/screenshots/06-ask-samjho.png) |
| *Required vs. optional tasks with progress tracking and clause warnings.* | *Document-specific suggested questions with verified source citations.* |

| Source Verification Viewer | Document Version Comparison |
| :---: | :---: |
| ![Original document panel opened from citation with highlighted line](docs/screenshots/05-source-verification.png) | ![Old vs revised rental agreement comparison](docs/screenshots/10-document-comparison.png) |
| *Hidden by default; clicking any citation opens and highlights the exact line.* | *Highlights substantive changes in rent, deposit, notice, and refunds.* |

| Document Upload Workspace | Mobile Responsive Layout |
| :---: | :---: |
| ![Samjho upload workspace with drag-and-drop and sample option](docs/screenshots/02-upload-workspace.png) | ![Samjho mobile responsive layout](docs/screenshots/11-mobile-responsive.png) |
| *Drag-and-drop PDF/photos, mobile camera capture, paste text, or sample.* | *Clean, overflow-free layout on mobile viewports.* |

---

## 🏗 Architecture

```mermaid
flowchart LR
    U[User Browser] -->|PDF / Photos / Text| API[Flask API]
    API --> VAL[File Signature & Limit Validation]
    VAL -->|Digital PDF| PYM[PyMuPDF Page & Line Extractor]
    VAL -->|Scanned PDF / Photos| OCR[Gemini Multimodal Transcription]
    PYM --> STORE[Session-Isolated In-Memory Store]
    OCR --> STORE
    STORE --> GEM[Gemini Structured JSON Analysis]
    GEM --> VER[Python Source Quotation Verifier]
    VER -->|Verified Facts, Checklist, Clauses & Questions| CACHE[Document & Translation Cache]
    CACHE --> DASH[Interactive Multilingual Dashboard]
    DASH -->|Switch Language| TRANS[Consolidated Structured Translation]
    TRANS --> CACHE
    DASH -->|Follow-up Question| QA[Document-Grounded Q&A]
```

### What Makes Samjho Different
1. **Source-Grounding First:** Every factual claim is verified in Python (`services/source_verifier.py`) against `[P{page}-L{line}]` identifiers using conservative whitespace normalization before receiving a **Source verified** badge.
2. **Untrusted Data Isolation:** Document text and user questions are treated strictly as data—prompt injections embedded inside uploaded documents are ignored, and no raw HTML from documents or AI output is ever injected into the DOM.
3. **Responsible AI Guardrails:** Samjho never displays fake legal risk percentages, never declares a document legally "safe", and refuses to make signing, financial, or medical decisions on the user's behalf.

---

## 🧭 How Samjho Works

1. **Upload your document** — Drop a digital PDF, upload or photograph printed pages, paste text, or click **Explore a sample**.
2. **Choose your preferred language** — Select **English**, **Hindi**, or **Gujarati** (and switch anytime without re-uploading).
3. **Understand important information** — Review the summary, red-highlighted deadlines, payments, responsibilities, and *Worth a Closer Look* clauses.
4. **Take informed action** — Check off your action list, export explicit deadlines to `.ics`, ask grounded follow-up questions, listen via Read-Aloud, and delete your document from session memory when done.

---

## 🛠 Technical Documentation

### Technology Stack
- **Frontend:** HTML5, CSS3 (CSS Variables, `Fraunces`, `Manrope`, `DM Sans`, `Noto Sans Gujarati`, `Noto Sans Devanagari`), Vanilla JavaScript, Lucide Icons, Web Speech API
- **Backend:** Python 3.13, Flask 3.1.3, Gunicorn 27.0.1, Pydantic 2.14.4
- **AI & Document Processing:** Google Gemini API (`google-genai` 3.9.0, default `gemini-3.5-flash-lite`), PyMuPDF 2.2, Pillow 13.0.0
- **Testing:** `pytest` 9.2.0

### Project Structure

```text
Samjho/
├── README.md
├── app.py                     # Flask app, routes, rate limiting, security headers
├── config.py                  # Environment-based configuration
├── requirements.txt           # Pinned Python dependencies
├── Dockerfile                 # Single-worker threaded Gunicorn container
├── .env.example               # Environment variable template
├── .gitignore
├── docs/
│   ├── assets/                # Brand logo SVG, demo GIF, social preview PNG
│   └── screenshots/           # Real application screenshots
├── prompts/                   # Separated Gemini system & user prompts
│   ├── analysis.py
│   ├── comparison.py
│   ├── document_chat.py
│   └── translation.py
├── schemas/                   # Pydantic structured output & API schemas
│   └── analysis.py
├── services/                  # Core backend services
│   ├── analysis_service.py
│   ├── calendar_service.py
│   ├── document_parser.py
│   ├── document_store.py
│   ├── gemini_service.py
│   └── source_verifier.py
├── static/
│   ├── css/style.css
│   └── js/
│       ├── app.js
│       └── speech.js
├── templates/
│   └── index.html
├── samples/                   # Fictional Indian rental agreements (v1, v2, JPGs)
└── tests/                     # Automated pytest suite
    ├── test_api.py
    ├── test_document_parser.py
    ├── test_security.py
    ├── test_source_verifier.py
    └── test_translation.py
```

### Local Installation & Setup

#### 1. Clone the repository and create a virtual environment

**Windows (PowerShell):**
```powershell
git clone https://github.com/Misari-Vadalia-13/Samjho.git
cd Samjho
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
git clone https://github.com/Misari-Vadalia-13/Samjho.git
cd Samjho
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

#### 2. Configure Environment Variables

Copy `.env.example` to `.env` and add your Gemini API key:

```env
GEMINI_API_KEY=your_google_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
FLASK_SECRET_KEY=replace_with_a_random_secret
UPSTASH_REDIS_REST_URL=
UPSTASH_REDIS_REST_TOKEN=
MAX_UPLOAD_MB=10
DOCUMENT_TTL_MINUTES=30
ENABLE_BACKGROUND_TRANSLATION=false
```

#### 3. Run the Application

**Development (Flask):**
```bash
python app.py
```
Open `http://127.0.0.1:5000` in your browser.

**Production (Gunicorn):**
```bash
gunicorn --bind 0.0.0.0:8080 --workers 1 --threads 8 --timeout 120 app:app
```

#### 4. Run Automated Tests

```bash
pytest -v
```
- **Observed Test Results:** `30 passed in 3.75s` covering digital/scanned PDF parsing, JPG preprocessing, file signature & size/page/encryption validation, independent source verification, session isolation, cross-instance Upstash Redis persistence & TTL expiration, missing production `FLASK_SECRET_KEY` guard, document deletion, XSS/prompt injection safety, consolidated translation & completeness validation, daily quota vs. temporary rate-limit retry handling, `.ics` calendar export, and version comparison.

### Backend API Endpoints

| Method & Route | Purpose |
| :--- | :--- |
| `GET /` | Serves the main single-page web interface |
| `GET /health` | Returns server status, configured model, and active document count |
| `GET /api/sample` | Checks availability of the fictional sample rental agreements |
| `POST /api/analyze` | Validates, extracts/transcribes, analyses, and verifies a document |
| `POST /api/translate` | Translates an existing stored analysis (or returns cached result) |
| `POST /api/ask` | Answers a follow-up question strictly grounded in the active document |
| `DELETE /api/document/<id>` | Deletes the document, extracted text, and cached translations from memory |
| `POST /api/compare` | Compares earlier and revised versions of a document |
| `POST /api/calendar` | Exports an explicit deadline as an RFC 5545 `.ics` calendar event |

### Deployment (Vercel Serverless + Upstash Redis)

For serverless deployments (such as Vercel), set these **Environment Variables** in your Vercel Project Settings:
- `GEMINI_API_KEY` — Your Google Gemini API key
- `GEMINI_MODEL` — `gemini-3.5-flash-lite`
- `FLASK_SECRET_KEY` — A fixed cryptographically random string (required so all serverless instances verify the same session cookie)
- `UPSTASH_REDIS_REST_URL` & `UPSTASH_REDIS_REST_TOKEN` — From the Vercel Marketplace **Upstash Redis** integration (free tier supported) so extracted text and cached translations are shared across serverless instances with automatic 30-minute TTL expiry
- `DOCUMENT_TTL_MINUTES` — `30`
- `ENABLE_BACKGROUND_TRANSLATION` — `false`

### Deployment (Google Cloud Run)

A [Dockerfile](file:///c:/Samjho/Dockerfile) is included using `--workers 1 --threads 8` so the in-memory session store remains consistent within a container instance:

```bash
gcloud run deploy samjho \
  --source . \
  --platform managed \
  --region asia-south1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_MODEL=gemini-3.5-flash-lite,MAX_UPLOAD_MB=10,DOCUMENT_TTL_MINUTES=30,ENABLE_BACKGROUND_TRANSLATION=false
```
Configure `GEMINI_API_KEY` and `FLASK_SECRET_KEY` via Cloud Run environment variables or Google Secret Manager.

### Privacy, Security & Known Limitations

- **No permanent storage:** Documents, extracted text, and translations live only in a bounded, TTL-expiring, session-isolated temporary store (`InMemoryDocumentStore` locally, or `UpstashRedisDocumentStore` via HTTPS REST API in serverless production) with a `30`-minute default TTL.
- **External AI & temporary storage notice:** Document contents are sent to Google Gemini for analysis, and when Upstash Redis is configured, extracted text and cached analyses are stored temporarily in Upstash Redis until expiry or deletion. Deleting a document in Samjho removes it and all cached translations immediately.
- **In-memory constraint:** Server restarts clear active sessions, and multi-worker deployments require replacing `DocumentStore` with a shared store such as Redis.
- **Browser speech availability:** Web Speech API voices (`hi-IN`, `gu-IN`) depend on the user's OS and browser; Samjho detects missing voices and displays a clear notice instead of reading Hindi/Gujarati with an English voice.

---

## 🏆 Hackathon Submission

| Field | Details |
| :--- | :--- |
| **Hackathon** | Edvinci AI Hackathon 2026 |
| **Problem Statement** | PS-03 — AI for Local Communities |
| **Project** | Samjho |
| **Developer** | Misari Vadalia |
| **Participation** | Solo |
| **AI-Assisted Development** | **Google Antigravity** (used for architecture planning, backend/frontend implementation, sample document generation, automated pytest authoring, and documentation) |

### Requirement Coverage

| Requirement | Status | Notes |
| :--- | :---: | :--- |
| Digital PDF, JPG/PNG, Camera & Pasted Text Upload | ✅ | Magic-byte, MIME, page/size, and encryption checks |
| Multilingual Explanations (`EN`, `HI`, `GU`) | ✅ | Consolidated translation + script completeness checks |
| Important Information & Rental-Specific Extraction | ✅ | 4 categories + explicit `"Not mentioned in the document"` |
| Interactive Action Checklist | ✅ | Required vs. optional, progress bar, preserved across switches |
| Source-Grounded Chat (*Ask Samjho*) | ✅ | Dynamic document-specific questions + verified citations |
| Clause Awareness (*Worth a Closer Look*) | ✅ | Practical consequences & polite questions without legal verdicts |
| Responsible AI & Localized Disclaimers | ✅ | Decision-question guardrails + external AI privacy notice |
| Read-Aloud, `.ics` Calendar, Version Compare, Simple Mode | ✅ | All 4 bonus features implemented and tested |

---

## 📌 GitHub Repository About Section

- **Suggested Description:** `Samjho — A multilingual, source-grounded AI assistant that transforms complex official documents into simple, actionable explanations.`
- **Suggested Topics:** `artificial-intelligence`, `gemini-api`, `flask`, `document-analysis`, `multilingual`, `accessibility`, `responsible-ai`, `civic-tech`, `python`, `hackathon`
- **Social Preview Image:** Ready at [docs/assets/social-preview.png](docs/assets/social-preview.png) (`1280 × 640`).

---

<div align="center">

**Built with care, for everyone who deserves to understand.**

Made by **Misari Vadalia**

*Samjho. — Because understanding shouldn't be a privilege.*

</div>
