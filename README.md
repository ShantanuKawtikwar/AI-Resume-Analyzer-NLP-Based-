# AI Resume Analyzer

An NLP-based Flask web app with a static frontend for Vercel. It compares a candidate's resume with a job description, estimates match strength, highlights missing skills, and simulates ATS-style ranking for multiple candidates.

## Features

- Resume parsing for `pdf`, `docx`, and `txt` files
- Skill extraction from resumes and job descriptions
- Resume-to-job matching using TF-IDF + cosine similarity
- Match score and ATS score generation
- Missing skill detection and resume improvement suggestions
- Multi-resume ATS ranking with shortlist filtering and CSV export

## Tech Stack

- Python
- Flask
- scikit-learn
- spaCy-compatible preprocessing fallback
- pypdf
- python-docx
- Vercel static frontend in `public/`

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

For Vercel local emulation:

```bash
vercel dev
```

Then open `http://127.0.0.1:5000`.

## How It Works

1. The app extracts text from an uploaded resume.
2. It parses common sections like skills, experience, and education.
3. It compares the resume with the job description using TF-IDF cosine similarity.
4. It measures skill overlap and ATS keyword coverage.
5. It exposes API routes and renders results in the browser:
   - Match score
   - ATS score
   - Missing skills
   - Keyword hits
   - Suggestions for improvement

## ATS Simulation

Upload multiple resumes with the same job description to:

- Rank candidates by relevance
- Filter them by a minimum threshold
- Export the ranking table as CSV

## Notes

- Skill extraction uses a curated vocabulary with synonym matching.
- Scores are heuristic and designed for screening support, not hiring decisions.
- The app works best with text-rich resumes that use standard section headings.
- The project is Vercel-ready:
  - `app.py` exports the Flask `app`
  - `public/` contains static assets
  - `vercel.json` configures the Python function
- Recommended upload size is under 4 MB per file to stay within Vercel Function request limits.

## API Endpoints

- `POST /api/analyze`
  - Form fields: `job_description`, `resume`
- `POST /api/rank`
  - Form fields: `job_description`, `threshold`, `resumes`
