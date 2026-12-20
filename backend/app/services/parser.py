"""Resume text extraction and lightweight information extraction."""

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pdfplumber
from docx import Document

from app.services.skills import extract_skills

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}

EDUCATION_LEVELS = ["high_school", "diploma", "bachelor", "master", "phd"]
EDUCATION_RANK = {level: i for i, level in enumerate(EDUCATION_LEVELS)}

_EDUCATION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("phd", re.compile(r"\b(ph\.?\s?d|doctorate|doctor of philosophy)\b", re.I)),
    # Two-letter abbreviations (B.E., M.S., ...) require dots, otherwise they
    # collide with ordinary words ("be", "me", "MS Excel").
    (
        "master",
        re.compile(
            r"\b(master'?s?\s+(?:of|in|degree)|master's|m\.?\s?tech|m\.?\s?sc\b|mba\b|m\.?\s?eng\b|mca\b|"
            r"post[- ]?graduate)|\bm\.\s?(?:s|e|a)\.",
            re.I,
        ),
    ),
    (
        "bachelor",
        re.compile(
            r"\b(bachelor'?s?|b\.?\s?tech|b\.?\s?sc\b|b\.?\s?eng\b|bca\b|undergraduate)|\bb\.\s?(?:s|e|a)\.",
            re.I,
        ),
    ),
    ("diploma", re.compile(r"\b((?<!school )diploma|associate'?s? degree)\b", re.I)),
    ("high_school", re.compile(r"\b(high school|secondary school|hsc|ssc|12th)\b", re.I)),
]

_EDUCATION_LINE = re.compile(
    r"\b(university|college|school|institute|degree|bachelor|master|b\.?\s?tech|m\.?\s?tech|"
    r"ph\.?\s?d|gpa|cgpa|graduat)",
    re.I,
)

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?)?\d{3,5}[\s.-]?\d{3,5}(?:[\s.-]?\d{2,4})?")
_EXPLICIT_YEARS = re.compile(
    r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\b(?:\s+of)?(?:\s+\w+){0,3}?\s+experience",
    re.I,
)
_EXPERIENCE_YEARS_AFTER = re.compile(
    r"experience\s*(?:of|:)?\s*(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)", re.I
)

_MONTHS = {
    m: i + 1
    for i, m in enumerate(
        ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    )
}
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATE = rf"(?:({_MONTH})\s*,?\s*)?((?:19|20)\d{{2}})"
_RANGE = re.compile(
    rf"{_DATE}\s*(?:-|–|—|to|until)\s*(?:{_DATE}|(present|current|now|till date|date))",
    re.I,
)

_NAME_STOPWORDS = {
    "resume", "curriculum", "vitae", "cv", "profile", "summary", "contact",
    "objective", "experience", "education", "skills",
}


class ResumeParseError(Exception):
    pass


@dataclass
class ParsedResume:
    text: str
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    skills: list[str] = field(default_factory=list)
    experience_years: float | None = None
    education_level: str | None = None


# --------------------------------------------------------------------------- text


def parse_pdf(file_path: str | Path) -> str:
    pages = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    return "\n".join(pages)


def parse_docx(file_path: str | Path) -> str:
    doc = Document(str(file_path))
    parts = [p.text for p in doc.paragraphs]
    # Many resume templates put content in tables.
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def parse_txt(file_path: str | Path) -> str:
    return Path(file_path).read_text(encoding="utf-8", errors="ignore")


def extract_text(file_path: str | Path) -> str:
    path = Path(file_path)
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            text = parse_pdf(path)
        elif ext == ".docx":
            text = parse_docx(path)
        elif ext == ".txt":
            text = parse_txt(path)
        else:
            raise ResumeParseError(f"Unsupported file type: {ext}")
    except ResumeParseError:
        raise
    except Exception as exc:  # corrupt/encrypted files raise library-specific errors
        raise ResumeParseError(f"Could not read {path.name}: {exc}") from exc

    text = text.replace("\x00", "").strip()
    if not text:
        raise ResumeParseError(
            f"No text found in {path.name} (scanned image PDFs are not supported)"
        )
    return text


# -------------------------------------------------------------------- extraction


def extract_email(text: str) -> str | None:
    m = _EMAIL.search(text)
    return m.group(0) if m else None


def extract_phone(text: str) -> str | None:
    for m in _PHONE.finditer(text):
        candidate = m.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        # Skip year ranges like "2019 2021" and other short numbers.
        if 10 <= len(digits) <= 15 and not re.fullmatch(r"((19|20)\d{2}\D*){2,}", candidate):
            return candidate
    return None


def extract_name(text: str) -> str | None:
    """Heuristic: the first short line made only of name-like words."""
    for line in text.splitlines()[:10]:
        line = line.strip()
        if not line or _EMAIL.search(line) or any(ch.isdigit() for ch in line):
            continue
        words = line.replace(",", " ").split()
        if not 2 <= len(words) <= 4:
            continue
        if any(w.lower().strip(":") in _NAME_STOPWORDS for w in words):
            continue
        if all(re.fullmatch(r"[A-Za-z][A-Za-z.'-]*", w) for w in words):
            return " ".join(w if not w.isupper() else w.capitalize() for w in words)
    return None


def _month_index(month: str | None, year: str) -> int:
    m = _MONTHS.get(month[:3].lower(), 1) if month else 1
    return int(year) * 12 + (m - 1)


def extract_experience_years(text: str, today: date | None = None) -> float | None:
    """Prefer an explicit "N years of experience" claim; otherwise sum the
    (merged) date ranges found on non-education lines."""
    explicit = [float(m.group(1)) for m in _EXPLICIT_YEARS.finditer(text)]
    explicit += [float(m.group(1)) for m in _EXPERIENCE_YEARS_AFTER.finditer(text)]
    explicit = [y for y in explicit if 0 < y <= 50]
    if explicit:
        return max(explicit)

    today = today or date.today()
    now_idx = today.year * 12 + today.month - 1
    intervals: list[tuple[int, int]] = []
    for line in text.splitlines():
        if _EDUCATION_LINE.search(line):
            continue
        for m in _RANGE.finditer(line):
            # Half-open month intervals: "Jan 2018 - Dec 2019" spans 24 months.
            start = _month_index(m.group(1), m.group(2))
            if m.group(5):  # "present"
                end = now_idx
            elif m.group(3) is None:  # "2019 - 2021": through the end of 2021
                end = _month_index(None, m.group(4)) + 12
            else:
                end = _month_index(m.group(3), m.group(4)) + 1
            end = min(end, now_idx + 1)
            if start < end:
                intervals.append((start, end))

    if not intervals:
        return None

    intervals.sort()
    total = 0
    cur_start, cur_end = intervals[0]
    for start, end in intervals[1:]:
        if start <= cur_end:
            cur_end = max(cur_end, end)
        else:
            total += cur_end - cur_start
            cur_start, cur_end = start, end
    total += cur_end - cur_start
    years = round(total / 12, 1)
    return years if years > 0 else None


def extract_education_level(text: str) -> str | None:
    for level, pattern in _EDUCATION_PATTERNS:  # ordered highest first
        if pattern.search(text):
            return level
    return None


def analyze_text(text: str) -> ParsedResume:
    return ParsedResume(
        text=text,
        name=extract_name(text),
        email=extract_email(text),
        phone=extract_phone(text),
        skills=extract_skills(text),
        experience_years=extract_experience_years(text),
        education_level=extract_education_level(text),
    )


def parse_resume(file_path: str | Path) -> ParsedResume:
    return analyze_text(extract_text(file_path))
