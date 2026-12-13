"""Temporary, session-isolated document storage for Samjho.

Supports:
1. UpstashRedisDocumentStore (recommended for Vercel / serverless):
   Shares temporary document state, extracted text, and cached translations
   across serverless function instances via Upstash Redis REST API with automatic
   TTL expiration.
2. InMemoryDocumentStore (local development / single-worker fallback):
   Thread-safe, bounded, expiring in-memory store.
"""

from __future__ import annotations

import json
import logging
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Optional, Protocol

import requests

logger = logging.getLogger(__name__)


class DocumentStoreError(Exception):
    """Raised when the backing temporary document store experiences an error."""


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


def _analysis_key(language: str, simple_mode: bool) -> str:
    return f"{language}:{'1' if simple_mode else '0'}"


@dataclass
class StoredDocument:
    """Representation of an uploaded and parsed document."""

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
    created_at: float = field(default_factory=time.time)
    expires_at: float = 0.0

    def get_analysis(self, language: str, simple_mode: bool) -> Optional[dict[str, Any]]:
        return self.analyses.get((language, simple_mode))

    def set_analysis(self, language: str, simple_mode: bool, data: dict[str, Any]) -> None:
        self.analyses[(language, simple_mode)] = data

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

    def to_storage_json(self) -> str:
        """Serialize document state for Redis (excluding bulky image data URLs)."""
        payload = {
            "document_id": self.document_id,
            "owner_session_id": self.owner_session_id,
            "filename": self.filename,
            "file_type": self.file_type,
            "size_bytes": self.size_bytes,
            "page_count": self.page_count,
            "pages": [
                {
                    "page_number": p.page_number,
                    "lines": [{"line_id": ln.line_id, "text": ln.text} for ln in p.lines],
                }
                for p in self.pages
            ],
            "formatted_text": self.formatted_text,
            "is_machine_transcribed": self.is_machine_transcribed,
            "extraction_warnings": list(self.extraction_warnings),
            "analyses": {
                _analysis_key(lang, simple): val
                for (lang, simple), val in self.analyses.items()
            },
            "created_at": self.created_at,
            "expires_at": self.expires_at,
        }
        return json.dumps(payload, ensure_ascii=False)

    @classmethod
    def from_storage_json(cls, raw_json: str) -> "StoredDocument":
        data = json.loads(raw_json)
        pages = [
            ExtractedPage(
                page_number=int(p["page_number"]),
                lines=[
                    ExtractedLine(line_id=str(ln["line_id"]), text=str(ln["text"]))
                    for ln in p.get("lines", [])
                ],
                preview_data_url=None,
            )
            for p in data.get("pages", [])
        ]
        analyses: dict[tuple[str, bool], dict[str, Any]] = {}
        for k, v in (data.get("analyses") or {}).items():
            if ":" in k:
                lang, simple_flag = k.split(":", 1)
                analyses[(lang, simple_flag == "1")] = v
        return cls(
            document_id=str(data["document_id"]),
            owner_session_id=str(data["owner_session_id"]),
            filename=str(data["filename"]),
            file_type=str(data["file_type"]),
            size_bytes=int(data["size_bytes"]),
            page_count=int(data["page_count"]),
            pages=pages,
            formatted_text=str(data["formatted_text"]),
            is_machine_transcribed=bool(data.get("is_machine_transcribed", False)),
            extraction_warnings=list(data.get("extraction_warnings", [])),
            analyses=analyses,
            created_at=float(data.get("created_at", time.time())),
            expires_at=float(data.get("expires_at", 0.0)),
        )


class BaseDocumentStore(Protocol):
    """Storage abstraction for temporary document persistence."""

    backend_name: str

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
    ) -> StoredDocument: ...

    def get_document(self, document_id: str, session_id: str) -> Optional[StoredDocument]: ...

    def save_analysis(
        self,
        document_id: str,
        session_id: str,
        language: str,
        simple_mode: bool,
        result_dict: dict[str, Any],
    ) -> bool: ...

    def delete_document(self, document_id: str, session_id: str) -> bool: ...

    def count(self) -> int: ...


class InMemoryDocumentStore:
    """Bounded, expiring, thread-safe in-memory store for local development."""

    backend_name = "in_memory"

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
        now = time.time()
        with self._lock:
            self._purge_expired_locked(now)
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
        if not document_id or not session_id:
            return None
        now = time.time()
        with self._lock:
            self._purge_expired_locked(now)
            doc = self._docs.get(document_id)
            if doc is None:
                return None
            if not secrets.compare_digest(doc.owner_session_id, session_id):
                return None
            return doc

    def save_analysis(
        self,
        document_id: str,
        session_id: str,
        language: str,
        simple_mode: bool,
        result_dict: dict[str, Any],
    ) -> bool:
        with self._lock:
            doc = self.get_document(document_id, session_id)
            if doc is None:
                return False
            doc.set_analysis(language, simple_mode, result_dict)
            return True

    def delete_document(self, document_id: str, session_id: str) -> bool:
        if not document_id or not session_id:
            return False
        now = time.time()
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
        now = time.time()
        with self._lock:
            self._purge_expired_locked(now)
            return len(self._docs)


class UpstashRedisDocumentStore:
    """Shared temporary document store backed by Upstash Redis REST API."""

    backend_name = "upstash_redis"

    def __init__(
        self,
        rest_url: str,
        rest_token: str,
        ttl_minutes: int = 30,
        timeout_seconds: int = 8,
    ) -> None:
        self._rest_url = rest_url.rstrip("/")
        self._rest_token = rest_token
        self._ttl_seconds = max(60, ttl_minutes * 60)
        self._timeout_seconds = timeout_seconds

    @staticmethod
    def _redis_key(document_id: str) -> str:
        return f"samjho:doc:{document_id}"

    def _command(self, *parts: Any) -> Any:
        try:
            resp = requests.post(
                self._rest_url,
                headers={
                    "Authorization": f"Bearer {self._rest_token}",
                    "Content-Type": "application/json",
                },
                json=list(parts),
                timeout=self._timeout_seconds,
            )
            if resp.status_code >= 400:
                logger.warning("Upstash Redis HTTP error: status=%s", resp.status_code)
                raise DocumentStoreError("Temporary document storage is currently unavailable.")
            payload = resp.json()
            if isinstance(payload, dict) and payload.get("error"):
                logger.warning("Upstash Redis command error")
                raise DocumentStoreError("Temporary document storage returned an error.")
            return payload.get("result") if isinstance(payload, dict) else payload
        except DocumentStoreError:
            raise
        except requests.RequestException as exc:
            logger.warning("Upstash Redis connection error: %s", type(exc).__name__)
            raise DocumentStoreError("Could not reach temporary document storage.") from exc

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
        now = time.time()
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
        self._command("SET", self._redis_key(doc_id), doc.to_storage_json(), "EX", self._ttl_seconds)
        return doc

    def get_document(self, document_id: str, session_id: str) -> Optional[StoredDocument]:
        if not document_id or not session_id:
            return None
        raw = self._command("GET", self._redis_key(document_id))
        if not raw:
            return None
        doc = StoredDocument.from_storage_json(raw)
        if not secrets.compare_digest(doc.owner_session_id, session_id):
            return None
        if doc.expires_at and doc.expires_at <= time.time():
            return None
        return doc

    def save_analysis(
        self,
        document_id: str,
        session_id: str,
        language: str,
        simple_mode: bool,
        result_dict: dict[str, Any],
    ) -> bool:
        doc = self.get_document(document_id, session_id)
        if doc is None:
            return False
        doc.set_analysis(language, simple_mode, result_dict)
        remaining_ttl = max(1, int(doc.expires_at - time.time())) if doc.expires_at else self._ttl_seconds
        self._command("SET", self._redis_key(document_id), doc.to_storage_json(), "EX", remaining_ttl)
        return True

    def delete_document(self, document_id: str, session_id: str) -> bool:
        doc = self.get_document(document_id, session_id)
        if doc is None:
            return False
        deleted = self._command("DEL", self._redis_key(document_id))
        return bool(deleted)

    def count(self) -> int:
        # Avoid expensive KEYS scan in production serverless; verify connectivity via PING
        try:
            self._command("PING")
        except DocumentStoreError:
            return -1
        return 0


def create_document_store(
    ttl_minutes: int = 30,
    max_documents: int = 100,
    upstash_url: str = "",
    upstash_token: str = "",
) -> BaseDocumentStore:
    """Select Upstash Redis when configured, otherwise fall back to in-memory store."""
    if upstash_url and upstash_token:
        return UpstashRedisDocumentStore(
            rest_url=upstash_url,
            rest_token=upstash_token,
            ttl_minutes=ttl_minutes,
        )
    return InMemoryDocumentStore(ttl_minutes=ttl_minutes, max_documents=max_documents)


# Backwards-compatible alias for existing imports
DocumentStore = InMemoryDocumentStore
