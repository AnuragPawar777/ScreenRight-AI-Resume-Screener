import io
import os
import shutil
import tempfile
from pathlib import Path

import pytest

# Configure an isolated environment before the app is imported.
_TMP = Path(tempfile.mkdtemp(prefix="screenright-tests-"))
os.environ["SCREENRIGHT_DATABASE_URL"] = f"sqlite:///{(_TMP / 'test.db').as_posix()}"
os.environ["SCREENRIGHT_UPLOAD_DIR"] = str(_TMP / "uploads")
os.environ["SCREENRIGHT_EMBEDDING_BACKEND"] = "tfidf"
os.environ["SCREENRIGHT_MAX_UPLOAD_MB"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

STRONG_RESUME = """Jane Doe
jane.doe@example.com | +1 415 555 0134

Summary
Backend engineer with 6 years of experience building Python APIs.

Skills
Python, FastAPI, Django, PostgreSQL, Docker, Kubernetes, AWS, REST APIs, Git

Experience
Senior Backend Engineer, Acme Corp — Jan 2021 - Present
Built FastAPI microservices on AWS with PostgreSQL and Docker.

Education
B.Tech in Computer Science, State University, 2014 - 2018
"""

WEAK_RESUME = """John Smith
john.smith@example.com

Graphic designer skilled in Photoshop and Illustrator.
Experience: 1 year at a print studio.
Education: High School diploma.
"""

JOB = {
    "title": "Senior Python Backend Engineer",
    "description": (
        "We are hiring a backend engineer to build Python APIs with FastAPI and "
        "PostgreSQL, deployed on AWS using Docker and Kubernetes."
    ),
    "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Kubernetes", "AWS"],
    "min_experience_years": 4,
    "education_level": "bachelor",
}


def make_pdf(text: str) -> bytes:
    """Build a minimal single-page PDF containing the given lines of text."""
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    lines = [l.encode("latin-1", "replace").decode("latin-1") for l in text.splitlines()]
    stream = "BT /F1 10 Tf 50 780 Td 12 TL " + " ".join(
        f"({esc(l)}) Tj T*" for l in lines
    ) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1"))
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    )
    return out.getvalue()


def make_docx(text: str) -> bytes:
    from docx import Document

    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:  # runs lifespan → creates tables
        yield c


@pytest.fixture()
def job(client):
    res = client.post("/jobs", json=JOB)
    assert res.status_code == 201, res.text
    return res.json()


def pytest_sessionfinish(session, exitstatus):
    engine.dispose()
    shutil.rmtree(_TMP, ignore_errors=True)
