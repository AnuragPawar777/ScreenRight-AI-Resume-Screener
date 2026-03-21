from fastapi import APIRouter
from app.services.parser import parse_pdf, parse_docx
from app.services.ai_engine import calculate_similarity

router = APIRouter()

@router.post("/score")
def score_resume(file_path: str, job_desc: str):

    if file_path.endswith(".pdf"):
        text = parse_pdf(file_path)
    else:
        text = parse_docx(file_path)

    score = calculate_similarity(text, job_desc)

    return {
        "score": round(score, 2),
        "status": "Strong Match" if score > 75 else "Moderate"
    }

    skills = extract_skills(text)
    
    return {
        "score": round(score, 2),
        "skills": skills,
        "match_level": "Strong" if score > 75 else "Moderate"
    }
    