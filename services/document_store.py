"""Thread-safe, bounded, expiring in-memory document store.

Limitations (documented for production readiness):
- Data is stored in process memory and is lost if the server restarts.
- Requires single-process Gunicorn deployment (e.g., 1 worker with multiple
  threads) unless replaced with a shared store such as Redis.
"""

from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ExtractedLine:
    """A single line of extracted or transcribed document text."""

    line_id: str
    text: str


@dataclass
class ExtractedPage:
    """A single page of extracted or transcribed document text."""

    page_number: int
    lines: list[ExtractedLine] = field(default_factory=list)
    preview_data_url: Optional[str] = None

    @property
    def full_text(self) -> str:
        return "\n".join(line.text for line in self.lines)


@dataclass
class StoredDocument:
    """In-memory representation of an uploaded and parsed document."""

    document_id: str
    owner_session_id: str
    filename: str
    file_type: str
    size_bytes: int
    page_count: int
    pages: list[ExtractedPage]
    formatted_text: str
    is_machine_transcribed: bool = False
    extraction_warnings: list[str] = field(default_factory=list)
    analyses: dict[tuple[str, bool], dict[str, Any]] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)
    created_at: float = field(default_factory=time.monotonic)
    expires_at: float = 0.0

    def to_metadata_dict(self) -> dict[str, Any]:
        """Return safe document metadata and page lines for the frontend."""
        return {
            "document_id": self.document_id,
            "filename": self.filename,
            "file_type": self.file_type,
            "size_bytes": self.size_bytes,
            "page_count": self.page_count,
            "is_machine_transcribed": self.is_machine_transcribed,
            "extraction_warnings": list(self.extraction_warnings),
            "pages": [
                {
                    "page_number": p.page_number,
                    "preview_data_url": p.preview_data_url,
                    "lines": [{"line_id": ln.line_id, "text": ln.text} for ln in p.lines],
                }
                for p in self.pages
            ],
        }


class DocumentStore:
    """Bounded, expiring, thread-safe in-memory store with session isolation."""

    def __init__(self, ttl_minutes: int = 30, max_documents: int = 100) -> None:
        self._ttl_seconds = max(60, ttl_minutes * 60)
        self._max_documents = max(1, max_documents)
        self._lock = threading.RLock()
        self._docs: dict[str, StoredDocument] = {}

    def _purge_expired_locked(self, now: float) -> None:
        expired_ids = [doc_id for doc_id, doc in self._docs.items() if doc.expires_at <= now]
        for doc_id in expired_ids:
            del self._docs[doc_id]

    def create_document(
        self,
        owner_session_id: str,
        filename: str,
        file_type: str,
        size_bytes: int,
        pages: list[ExtractedPage],
        formatted_text: str,
        is_machine_transcribed: bool = False,
        extraction_warnings: Optional[list[str]] = None,
    ) -> StoredDocument:
        """Store a parsed document and return its record with a random ID."""
        now = time.monotonic()
        with self._lock:
            self._purge_expired_locked(now)
            # Evict oldest if at capacity
            while len(self._docs) >= self._max_documents:
                oldest_id = min(self._docs, key=lambda k: self._docs[k].created_at)
                del self._docs[oldest_id]

            doc_id = secrets.token_urlsafe(24)
            doc = StoredDocument(
                document_id=doc_id,
                owner_session_id=owner_session_id,
                filename=filename,
                file_type=file_type,
                size_bytes=size_bytes,
                page_count=len(pages),
                pages=pages,
                formatted_text=formatted_text,
                is_machine_transcribed=is_machine_transcribed,
                extraction_warnings=list(extraction_warnings or []),
                created_at=now,
                expires_at=now + self._ttl_seconds,
            )
            self._docs[doc_id] = doc
            return doc

    def get_document(self, document_id: str, session_id: str) -> Optional[StoredDocument]:
        """Retrieve a document only if it exists, is not expired, and belongs to session_id."""
        if not document_id or not session_id:
            return None
        now = time.monotonic()
        with self._lock:
            self._purge_expired_locked(now)
            doc = self._docs.get(document_id)
            if doc is None:
                return None
            if not secrets.compare_digest(doc.owner_session_id, session_id):
                return None
            return doc

    def delete_document(self, document_id: str, session_id: str) -> bool:
        """Delete a document if owned by session_id. Returns True if deleted."""
        if not document_id or not session_id:
            return False
        now = time.monotonic()
        with self._lock:
            self._purge_expired_locked(now)
            doc = self._docs.get(document_id)
            if doc is None:
                return False
            if not secrets.compare_digest(doc.owner_session_id, session_id):
                return False
            del self._docs[document_id]
            return True

    def count(self) -> int:
        """Return count of active non-expired documents."""
        now = time.monotonic()
        with self._lock:
            self._purge_expired_locked(now)
            return len(self._docs)
