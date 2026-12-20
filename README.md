# 🚀 ScreenRight – AI Resume Screener

An AI-powered Applicant Tracking System (ATS) that analyzes resumes, ranks candidates, and provides intelligent insights to help recruiters shortlist faster and smarter.

---

## 📌 Overview

ScreenRight is a full-stack SaaS application designed to automate resume screening using Natural Language Processing (NLP).
It extracts key information from resumes, compares candidates against job descriptions, and generates AI-driven match scores with explainable insights.

---

## ✨ Features

### 🔍 AI Resume Screening

* Bulk upload resumes (PDF / DOCX / TXT, up to 50 per batch) per job opening
* Extracts name, email, phone, skills (~90-skill taxonomy with aliases), years of experience and education level
* Duplicate detection, file-type validation (extension + magic bytes) and size limits

### 📊 Explainable Fit Score

Each candidate gets a 0–100 score combining four weighted components:

| Component | Default weight | How it is computed |
|---|---|---|
| Skills | 40% | Share of the job's required skills found in the resume |
| Semantic | 35% | Embedding (or TF-IDF) similarity between resume and job description |
| Experience | 15% | Detected years vs. the job's minimum |
| Education | 10% | Highest detected degree vs. the job's minimum |

Weights are customisable per job; criteria a job doesn't specify are dropped and the rest re-normalised. Every score ships with matched/missing skills and plain-language reasons. Editing a job re-scores its candidates automatically.

### 📁 Candidate Management

* Ranked candidate table with search, status / match-level / skill / min-score filters and sorting
* Candidate detail panel: score breakdown, skills, extracted text, notes, resume download
* Pipeline statuses (new → shortlisted → interviewing → hired / rejected), bulk actions
* CSV export (filtered or selected candidates)

### 📈 Analytics

* Hiring funnel, score distribution, most common skills, most frequently missing skills
* Per-job or across all jobs

### ⚡ Quick Score

* Score a single resume against any job description without saving anything

---

## 🛠️ Tech Stack

### 💻 Frontend

* React.js
* Tailwind CSS

### ⚙️ Backend

* FastAPI (Python)

### 🧠 AI / ML

* Sentence Transformers (`all-MiniLM-L6-v2` embeddings) — optional
* TF-IDF + cosine similarity (scikit-learn) — automatic fallback when sentence-transformers isn't installed

### 📄 Resume Parsing

* pdfplumber
* python-docx

### 🗄️ Database

* SQLite by default via SQLAlchemy; set `SCREENRIGHT_DATABASE_URL` to use PostgreSQL

---

## 🧩 System Architecture

Frontend (React)
⬇
FastAPI Backend
⬇
AI Engine (NLP + Scoring)
⬇
Database (SQLite / PostgreSQL)

---

## 📸 Screenshots


* Landing Page
* Dashboard
* Candidate Detail View
* Analytics Panel

---

## ⚙️ Installation & Setup

Requirements: Python 3.11+, Node.js 20+.

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/AnuragPawar777/ScreenRight-AI-Resume-Screener.git
cd ScreenRight-AI-Resume-Screener
```

### 2️⃣ Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt          # lightweight (TF-IDF matching)
# pip install -r requirements-ml.txt     # optional: semantic embeddings (~2 GB with PyTorch)
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000 — interactive docs at http://localhost:8000/docs.
`GET /health` reports which similarity backend is active. Configuration is via
environment variables or a `.env` file; see [`backend/.env.example`](backend/.env.example).

### 3️⃣ Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. In development, Vite proxies `/api` to the backend on port 8000.
For a separate deployment, set `VITE_API_URL` to the backend URL and add the frontend origin to
`SCREENRIGHT_CORS_ORIGINS`.

### 🧪 Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

---

## 🧪 API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/jobs` | Create a job opening |
| `GET` | `/jobs` | List jobs with candidate counts and average score |
| `GET / PATCH / DELETE` | `/jobs/{id}` | Read, update (auto re-scores) or delete a job |
| `POST` | `/jobs/{id}/rescore` | Re-score all candidates for a job |
| `POST` | `/jobs/{id}/resumes` | Upload resumes (multipart field `files`, repeatable) |
| `GET` | `/jobs/{id}/candidates` | Ranked candidates; filters: `search`, `status`, `skills`, `min_score`, `min_experience`, `match_level`, `sort` |
| `GET` | `/jobs/{id}/candidates/export` | CSV export (same filters, plus `ids`) |
| `GET / PATCH / DELETE` | `/candidates/{id}` | Candidate detail, update status/notes, delete |
| `GET` | `/candidates/{id}/resume` | Download the original resume |
| `POST` | `/candidates/bulk-status` | `{ "ids": [...], "status": "shortlisted" }` |
| `POST` | `/candidates/bulk-delete` | `{ "ids": [...] }` |
| `GET` | `/analytics` | Funnel, score distribution, skill stats (`?job_id=` optional) |
| `POST` | `/score` | Stateless scoring of one resume (`file`, `job_desc`, optional `required_skills`, `min_experience_years`, `education_level`) |

---

## 📂 Project Structure

```
backend/
  app/
    main.py            FastAPI app, CORS, router wiring
    config.py          Settings (env vars prefixed SCREENRIGHT_)
    database.py        SQLAlchemy engine/session
    schemas.py         Pydantic request/response models
    models/            ORM models (Job, Candidate)
    routes/            jobs, upload, candidates, analytics, scoring
    services/          parser, skills, ai_engine (scoring), screening
    utils/helpers.py   Safe upload storage & validation
  tests/               pytest suite
frontend/
  src/
    api.js             API client
    pages/             Jobs, Job detail, Analytics, Quick score
    components/        UI primitives, dropzone, candidate panel, charts
```

---

## 📈 Future Improvements

* Advanced NLP (NER for experience extraction)
* Real-time collaboration for recruiters
* Resume highlighting & keyword detection
* AI interview recommendations
* Live deployment (Vercel + Render)
* Authentication & user roles, audit logs
* OCR for scanned (image-only) PDFs
* Database migrations (Alembic) and background job queue for large batches
* ATS & email integrations, bias/demographic reporting

---

## 💡 Use Cases

* Recruitment agencies
* HR teams & startups
* College placement cells
* Freelance recruiters

---

## 🧠 Key Learnings

* Building scalable AI-powered systems
* NLP-based similarity scoring
* Designing real-world SaaS dashboards
* Backend architecture with FastAPI

---

## 🤝 Contributing

Contributions are welcome! Feel free to fork the repo and submit a pull request.

---

## 📬 Contact

If you’d like to collaborate or have feedback:

* GitHub: https://github.com/AnuragPawar777
* LinkedIn: https://www.linkedin.com/in/anurag-pawar-a3a288321/

---

## ⭐ Support

If you found this project useful, consider giving it a ⭐ on GitHub!

---
