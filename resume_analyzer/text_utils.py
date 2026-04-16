"""Text preprocessing helpers used by parsing and scoring."""

from __future__ import annotations

import re
from collections import Counter

from .constants import DEFAULT_STOP_WORDS, SKILL_SYNONYMS

try:
    import spacy

    _NLP = spacy.blank("en")
    STOP_WORDS = set(_NLP.Defaults.stop_words) | DEFAULT_STOP_WORDS
except Exception:  # pragma: no cover - optional dependency fallback
    _NLP = None
    STOP_WORDS = DEFAULT_STOP_WORDS


SKILL_PATTERNS = {
    skill: [re.compile(rf"(?<!\w){re.escape(variant.lower())}(?!\w)") for variant in variants]
    for skill, variants in SKILL_SYNONYMS.items()
}


def normalize_text(text: str) -> str:
    """Collapse whitespace and normalize casing."""
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize(text: str) -> list[str]:
    """Tokenize text with spaCy when available, otherwise fall back to regex."""
    if _NLP is not None:
        return [
            token.text.lower()
            for token in _NLP(text)
            if not token.is_space and not token.is_punct
        ]
    return re.findall(r"[A-Za-z][A-Za-z0-9+#.\-/]{1,}", text.lower())


def extract_skills(text: str) -> list[str]:
    """Extract canonical skills from raw text using a curated synonym list."""
    lowered = normalize_text(text).lower()
    found = []
    for skill, patterns in SKILL_PATTERNS.items():
        if any(pattern.search(lowered) for pattern in patterns):
            found.append(skill)
    return sorted(found)


def extract_top_keywords(text: str, limit: int = 15) -> list[str]:
    """Return the most frequent meaningful keywords from a job description."""
    tokens = tokenize(text)
    filtered = [
        token
        for token in tokens
        if token not in STOP_WORDS
        and len(token) > 2
        and not token.isdigit()
        and not token.startswith("http")
    ]
    counts = Counter(filtered)
    return [token for token, _ in counts.most_common(limit)]


def keyword_hit_counts(text: str, keywords: list[str]) -> list[tuple[str, int]]:
    """Count occurrences of keyword phrases in a body of text."""
    lowered = normalize_text(text).lower()
    hits = []
    for keyword in keywords:
        count = len(re.findall(rf"(?<!\w){re.escape(keyword.lower())}(?!\w)", lowered))
        if count:
            hits.append((keyword, count))
    hits.sort(key=lambda item: (-item[1], item[0]))
    return hits
