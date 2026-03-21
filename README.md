# 🚀 ScreenRight – AI Resume Screener

An AI-powered Applicant Tracking System (ATS) that analyzes resumes, ranks candidates, and provides intelligent insights to help recruiters shortlist faster and smarter.

---

## 📌 Overview

ScreenRight is a full-stack SaaS application designed to automate resume screening using Natural Language Processing (NLP).
It extracts key information from resumes, compares candidates against job descriptions, and generates AI-driven match scores with explainable insights.

---

## ✨ Features

### 🔍 AI Resume Screening

* Upload resumes (PDF/DOCX)
* Extract and process candidate data
* Compare with job descriptions using NLP

### 📊 Smart Candidate Ranking

* AI-based similarity scoring
* Fit score (skills, experience, education, culture)
* Ranked candidate list

### 🧠 AI Insights & Explainability

* Skill match analysis
* Missing skills detection
* Explainable scoring breakdown

### 📁 Dashboard & Management

* Candidate filtering (skills, experience, location)
* Search and sorting
* Bulk actions (shortlist, reject, export)

### 📈 Analytics & Reports

* Hiring funnel visualization
* Time-to-hire metrics
* Skill trend analysis
* Bias & demographic insights

### ⚙️ Settings & Integrations

* Custom scoring rules
* AI sensitivity tuning
* ATS & email integrations
* Security & audit logs

---

## 🛠️ Tech Stack

### 💻 Frontend

* React.js
* Tailwind CSS

### ⚙️ Backend

* FastAPI (Python)

### 🧠 AI / ML

* Sentence Transformers (Embeddings)
* Cosine Similarity (Matching Engine)

### 📄 Resume Parsing

* pdfplumber
* python-docx

### 🗄️ Database

* PostgreSQL (planned)

---

## 🧩 System Architecture

Frontend (React)
⬇
FastAPI Backend
⬇
AI Engine (NLP + Scoring)
⬇
Database (PostgreSQL)

---

## 📸 Screenshots


* Landing Page
* Dashboard
* Candidate Detail View
* Analytics Panel

---

## ⚙️ Installation & Setup

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/your-username/ai-resume-screener.git
cd ai-resume-screener
```

---

### 2️⃣ Backend Setup

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

---

### 3️⃣ Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

---

## 🧪 API Endpoints

### 📤 Upload Resume

```
POST /upload
```

### 🧠 Score Resume

```
POST /score
```

---

## 📈 Future Improvements

* Advanced NLP (NER for experience extraction)
* Real-time collaboration for recruiters
* Resume highlighting & keyword detection
* AI interview recommendations
* Live deployment (Vercel + Render)
* Authentication & user roles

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
