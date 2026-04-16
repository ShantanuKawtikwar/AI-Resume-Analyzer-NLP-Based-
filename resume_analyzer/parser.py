"""Resume and job-description document parsing utilities."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass

from docx import Document
from pypdf import PdfReader

from .constants import SECTION_PATTERNS
from .text_utils import normalize_text


@dataclass(slots=True)
class ParsedDocument:
    file_name: str
    text: str
    raw_text: str
    sections: dict[str, str]
    email: str | None
    phone: str | None


def parse_document(file_bytes: bytes, file_name: str) -> ParsedDocument:
    """Extract text, sections, and basic contact information from an uploaded file."""
    raw_text = _extract_text(file_bytes, file_name)
    text = normalize_text(raw_text)
    return ParsedDocument(
        file_name=file_name,
        text=text,
        raw_text=raw_text,
        sections=split_sections(raw_text),
        email=_extract_email(text),
        phone=_extract_phone(text),
    )


def split_sections(text: str) -> dict[str, str]:
    """Split a resume into common sections using heading heuristics."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return {}

    headings = []
    for index, line in enumerate(lines):
        lowered = line.lower().rstrip(":")
        for name, pattern in SECTION_PATTERNS.items():
            if re.fullmatch(rf"(?:{pattern})", lowered):
                headings.append((index, name))
                break

    if not headings:
        return {}

    sections: dict[str, str] = {}
    for position, (start_index, name) in enumerate(headings):
        end_index = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        content = normalize_text(" ".join(lines[start_index + 1 : end_index]))
        if content:
            sections[name] = content
    return sections


def _extract_text(file_bytes: bytes, file_name: str) -> str:
    suffix = file_name.lower().rsplit(".", maxsplit=1)[-1]

    if suffix == "txt":
        return file_bytes.decode("utf-8", errors="ignore")

    if suffix == "pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if suffix == "docx":
        document = Document(io.BytesIO(file_bytes))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    raise ValueError(f"Unsupported file type: .{suffix}")


def _extract_email(text: str) -> str | None:
    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return match.group(0) if match else None


def _extract_phone(text: str) -> str | None:
    match = re.search(r"(\+?\d[\d\s().-]{8,}\d)", text)
    return normalize_text(match.group(0)) if match else None
