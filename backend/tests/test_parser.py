from datetime import date

from app.services.parser import (
    analyze_text,
    extract_education_level,
    extract_experience_years,
    extract_name,
    extract_phone,
)
from app.services.skills import extract_skills, normalize_skill
from tests.conftest import STRONG_RESUME


def test_skill_boundaries():
    skills = extract_skills("Expert in JavaScript and PostgreSQL; some C++ and C#.")
    assert "javascript" in skills and "java" not in skills
    assert "postgresql" in skills and "sql" not in skills
    assert "c++" in skills and "c#" in skills


def test_skill_aliases_and_common_words():
    assert extract_skills("Deployed on k8s with Node.js") == ["node.js", "kubernetes"]
    assert extract_skills("I rest on weekends and express ideas clearly") == []
    assert normalize_skill(" ReactJS ") == "react"


def test_education_levels():
    assert extract_education_level("M.Tech in AI, B.Tech CSE") == "master"
    assert extract_education_level("B.E. in Mechanical") == "bachelor"
    assert extract_education_level("PhD in Physics") == "phd"
    assert extract_education_level("High School diploma") == "high_school"
    assert extract_education_level("Diploma in Electronics") == "diploma"
    # Ordinary words must not be mistaken for degrees.
    assert extract_education_level("Scrum Master, contact me, MS Excel, to be") is None


def test_experience_explicit_and_ranges():
    assert extract_experience_years("Over 7+ years of professional experience") == 7
    text = "Engineer, X Corp, Jan 2018 - Dec 2019\nLead, Y Inc, Jan 2020 - Present"
    assert extract_experience_years(text, today=date(2022, 1, 15)) == 4.0
    # Education ranges are ignored.
    assert extract_experience_years("B.Tech, University, 2014 - 2018") is None


def test_contact_extraction():
    parsed = analyze_text(STRONG_RESUME)
    assert parsed.name == "Jane Doe"
    assert parsed.email == "jane.doe@example.com"
    assert parsed.phone is not None and parsed.phone.startswith("+1")
    assert parsed.education_level == "bachelor"
    assert parsed.experience_years == 6
    assert extract_phone("Worked 2019 2021 at X") is None
    assert extract_name("RESUME\nJOHN A SMITH\nEngineer") == "John A Smith"
