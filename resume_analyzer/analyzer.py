"""Core scoring and ATS simulation logic."""

from __future__ import annotations

import re
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .parser import ParsedDocument
from .text_utils import extract_skills, extract_top_keywords, keyword_hit_counts


@dataclass(slots=True)
class AnalysisResult:
    source_file: str
    candidate_name: str
    match_score: int
    ats_score: int
    semantic_similarity: float
    skill_coverage: float
    matched_skills: list[str]
    missing_skills: list[str]
    suggestions: list[str]
    keyword_hits: list[tuple[str, int]]
    extracted_skills: list[str]
    extracted_sections: dict[str, str]
    email: str | None
    phone: str | None


def analyze_resume(parsed_resume: ParsedDocument, job_description: str) -> AnalysisResult:
    """Score a parsed resume against a job description."""
    resume_text = parsed_resume.text
    jd_text = job_description.strip()

    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)
    matched_skills = sorted(set(resume_skills) & set(jd_skills))
    missing_skills = sorted(set(jd_skills) - set(resume_skills))

    semantic_similarity = _semantic_similarity(resume_text, jd_text)
    skill_coverage = len(matched_skills) / max(len(jd_skills), 1)
    section_score = _section_completeness(parsed_resume.sections)

    ats_keywords = list(dict.fromkeys(jd_skills + extract_top_keywords(jd_text)))
    keyword_hits = keyword_hit_counts(resume_text, ats_keywords)
    keyword_coverage = len({keyword for keyword, _ in keyword_hits}) / max(len(ats_keywords), 1)

    match_score = round((0.55 * semantic_similarity + 0.35 * skill_coverage + 0.10 * section_score) * 100)
    ats_score = round((0.50 * keyword_coverage + 0.30 * skill_coverage + 0.20 * section_score) * 100)

    return AnalysisResult(
        source_file=parsed_resume.file_name,
        candidate_name=_candidate_name(parsed_resume.file_name, parsed_resume.raw_text),
        match_score=max(0, min(100, match_score)),
        ats_score=max(0, min(100, ats_score)),
        semantic_similarity=semantic_similarity,
        skill_coverage=skill_coverage,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        suggestions=_build_suggestions(parsed_resume, jd_text, matched_skills, missing_skills, semantic_similarity),
        keyword_hits=keyword_hits[:10],
        extracted_skills=resume_skills,
        extracted_sections=parsed_resume.sections,
        email=parsed_resume.email,
        phone=parsed_resume.phone,
    )


def _semantic_similarity(resume_text: str, job_description: str) -> float:
    if not re.search(r"[A-Za-z0-9]", resume_text) or not re.search(r"[A-Za-z0-9]", job_description):
        return 0.0
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    try:
        matrix = vectorizer.fit_transform([resume_text, job_description])
    except ValueError:
        return 0.0
    return float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])


def _section_completeness(sections: dict[str, str]) -> float:
    expected = ("summary", "skills", "experience", "education")
    score = sum(bool(sections.get(name)) for name in expected)
    return score / len(expected)


def _candidate_name(file_name: str, resume_text: str) -> str:
    first_line = next((line.strip() for line in resume_text.splitlines() if line.strip()), "")
    if 1 <= len(first_line.split()) <= 4 and not re.search(r"[@\d]", first_line):
        return first_line.title()
    stem = file_name.rsplit(".", maxsplit=1)[0]
    return stem.replace("_", " ").replace("-", " ").title()


def _build_suggestions(
    parsed_resume: ParsedDocument,
    job_description: str,
    matched_skills: list[str],
    missing_skills: list[str],
    semantic_similarity: float,
) -> list[str]:
    suggestions: list[str] = []
    sections = parsed_resume.sections

    if missing_skills:
        skills_text = ", ".join(missing_skills[:6])
        suggestions.append(f"Add evidence for these job-critical skills where truthful: {skills_text}.")

    if semantic_similarity < 0.55:
        suggestions.append("Rewrite the summary section to mirror the role's domain, responsibilities, and target outcomes.")

    experience_text = sections.get("experience", "")
    if not experience_text:
        suggestions.append("Add a dedicated experience section with role names, dates, and outcome-focused bullet points.")
    elif not re.search(r"\b\d+(?:[%+]|x|k|m| years?)?\b", experience_text.lower()):
        suggestions.append("Quantify impact in the experience section with numbers such as percentages, revenue, time saved, or volume handled.")

    if not sections.get("skills"):
        suggestions.append("Create a dedicated skills section so ATS scanners can find keywords quickly.")

    if re.search(r"\b(bachelor|master|degree|b\.tech|btech|m\.tech|mba)\b", job_description.lower()) and not sections.get("education"):
        suggestions.append("Include an education section because the job description explicitly references degree requirements.")

    if len(matched_skills) < 3:
        suggestions.append("Tailor project and experience phrasing using the exact terminology from the job description.")

    return suggestions[:5]
