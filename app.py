from __future__ import annotations

from dataclasses import asdict
from typing import Any

from flask import Flask, jsonify, redirect, request

from resume_analyzer import analyze_resume, parse_document


ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
MAX_UPLOAD_SIZE = 4 * 1024 * 1024

app = Flask(__name__, static_folder="public", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_SIZE


@app.get("/")
def home() -> Any:
    return app.send_static_file("index.html")


@app.get("/api/health")
def health() -> Any:
    return jsonify({"status": "ok"})


@app.post("/api/analyze")
def analyze_single_resume() -> Any:
    job_description = (request.form.get("job_description") or "").strip()
    resume_file = request.files.get("resume")

    if not job_description:
        return jsonify({"error": "Job description is required."}), 400

    if resume_file is None or not resume_file.filename:
        return jsonify({"error": "A resume file is required."}), 400

    if not _is_allowed_file(resume_file.filename):
        return jsonify({"error": "Unsupported file type. Use pdf, docx, or txt."}), 400

    try:
        parsed = parse_document(resume_file.read(), resume_file.filename)
        result = analyze_resume(parsed, job_description)
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except Exception as error:  # pragma: no cover - runtime safeguard
        return jsonify({"error": f"Resume analysis failed: {error}"}), 500

    return jsonify(_serialize_result(result))


@app.post("/api/rank")
def rank_resumes() -> Any:
    job_description = (request.form.get("job_description") or "").strip()
    threshold = _parse_threshold(request.form.get("threshold", "60"))
    resume_files = [file for file in request.files.getlist("resumes") if file and file.filename]

    if not job_description:
        return jsonify({"error": "Job description is required."}), 400

    if not resume_files:
        return jsonify({"error": "Upload at least one resume."}), 400

    results = []
    failures = []
    for resume_file in resume_files:
        if not _is_allowed_file(resume_file.filename):
            failures.append(
                {
                    "file": resume_file.filename,
                    "error": "Unsupported file type. Use pdf, docx, or txt.",
                }
            )
            continue

        try:
            parsed = parse_document(resume_file.read(), resume_file.filename)
            results.append(analyze_resume(parsed, job_description))
        except Exception as error:  # pragma: no cover - runtime safeguard
            failures.append({"file": resume_file.filename, "error": str(error)})

    if not results:
        return jsonify({"error": "No resumes could be analyzed.", "failures": failures}), 400

    ordered_results = sorted(
        results,
        key=lambda item: (-item.match_score, -item.ats_score, item.candidate_name),
    )
    rankings = []
    for index, result in enumerate(ordered_results, start=1):
        rankings.append(
            {
                "rank": index,
                "candidate_name": result.candidate_name,
                "source_file": result.source_file,
                "match_score": result.match_score,
                "ats_score": result.ats_score,
                "skill_coverage": round(result.skill_coverage * 100),
                "matched_skills_count": len(result.matched_skills),
                "missing_skills_count": len(result.missing_skills),
                "status": "Shortlisted" if result.match_score >= threshold else "Filtered Out",
            }
        )

    shortlisted = [row for row in rankings if row["match_score"] >= threshold]

    return jsonify(
        {
            "threshold": threshold,
            "rankings": rankings,
            "shortlisted": shortlisted,
            "top_candidate": _serialize_result(ordered_results[0]),
            "failures": failures,
        }
    )


@app.errorhandler(413)
def request_entity_too_large(_: Exception) -> Any:
    return jsonify({"error": "Uploaded file is too large. Keep each file under 4 MB."}), 413


@app.get("/favicon.ico")
def favicon() -> Any:
    return redirect("/favicon.svg", code=307)


def _serialize_result(result: Any) -> dict[str, Any]:
    payload = asdict(result)
    payload["semantic_similarity"] = round(result.semantic_similarity * 100, 2)
    payload["skill_coverage"] = round(result.skill_coverage * 100, 2)
    payload["keyword_hits"] = [
        {"keyword": keyword, "hits": hits} for keyword, hits in result.keyword_hits
    ]
    return payload


def _is_allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", maxsplit=1)[-1].lower() in ALLOWED_EXTENSIONS


def _parse_threshold(raw_threshold: str) -> int:
    try:
        threshold = int(raw_threshold)
    except ValueError:
        return 60
    return max(0, min(100, threshold))


if __name__ == "__main__":
    app.run(debug=True)
