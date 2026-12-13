"""ICS calendar event generation for explicit document deadlines."""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Optional

_MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

_AMBIGUOUS_HINTS = (
    "within",
    "after",
    "before",
    "upon",
    "if ",
    "unless",
    "or ",
    "approx",
    "around",
    "conditional",
    "every month",
    "monthly",
)


class CalendarExportError(Exception):
    """Raised when a deadline cannot be safely exported without confirmation."""


def parse_explicit_date(deadline_str: str) -> tuple[Optional[date], bool]:
    """Attempt to parse an explicit calendar date.

    Returns (parsed_date, is_ambiguous).
    Never invents a time; returns a date-only object.
    """
    raw = (deadline_str or "").strip()
    if not raw:
        return None, True

    lowered = raw.lower()
    is_ambiguous = any(hint in lowered for hint in _AMBIGUOUS_HINTS)

    # 1. ISO YYYY-MM-DD
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", raw)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3))), is_ambiguous
        except ValueError:
            pass

    # 2. DD/MM/YYYY or DD-MM-YYYY
    m = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", raw)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return date(y, mo, d), is_ambiguous
        except ValueError:
            pass

    # 3. DD Month YYYY (e.g. "15 January 2026" or "15th Jan 2026")
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(\d{4})\b", raw)
    if m:
        d = int(m.group(1))
        mo = _MONTHS.get(m.group(2).lower())
        y = int(m.group(3))
        if mo:
            try:
                return date(y, mo, d), is_ambiguous
            except ValueError:
                pass

    # 4. Month DD, YYYY (e.g. "January 15, 2026")
    m = re.search(r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", raw)
    if m:
        mo = _MONTHS.get(m.group(1).lower())
        d = int(m.group(2))
        y = int(m.group(3))
        if mo:
            try:
                return date(y, mo, d), is_ambiguous
            except ValueError:
                pass

    return None, True


def _escape_ics(text: str) -> str:
    return (
        (text or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def generate_ics_event(
    title: str,
    deadline_str: str,
    description: str = "",
    confirmed: bool = False,
) -> str:
    """Generate an RFC 5545 all-day .ics calendar event for an explicit deadline."""
    parsed_date, is_ambiguous = parse_explicit_date(deadline_str)
    if parsed_date is None:
        raise CalendarExportError(
            "This deadline does not contain a specific calendar date (for example, DD/MM/YYYY) and cannot be exported automatically."
        )
    if is_ambiguous and not confirmed:
        raise CalendarExportError(
            "This deadline appears conditional or recurring. Please confirm before exporting."
        )

    dt_start = parsed_date.strftime("%Y%m%d")
    dt_end = (parsed_date + timedelta(days=1)).strftime("%Y%m%d")
    dt_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    uid = f"{uuid.uuid4()}@samjho.app"

    safe_summary = _escape_ics(title.strip()[:120] or "Document Deadline")
    safe_desc = _escape_ics(
        f"Reminder from Samjho. Original deadline: {deadline_str.strip()}. "
        f"{description.strip()[:240]}"
    )

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Samjho//Document Deadline//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{dt_stamp}",
        f"DTSTART;VALUE=DATE:{dt_start}",
        f"DTEND;VALUE=DATE:{dt_end}",
        f"SUMMARY:{safe_summary}",
        f"DESCRIPTION:{safe_desc}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"
