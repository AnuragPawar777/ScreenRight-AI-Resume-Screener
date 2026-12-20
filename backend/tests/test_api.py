from tests.conftest import JOB, STRONG_RESUME, WEAK_RESUME, make_docx, make_pdf


def _upload(client, job_id, files):
    return client.post(f"/jobs/{job_id}/resumes", files=[("files", f) for f in files])


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "similarity_backend": "tfidf"}


def test_job_crud(client, job):
    assert job["effective_skills"] == [
        "python", "fastapi", "postgresql", "docker", "kubernetes", "aws"
    ]
    assert [j["id"] for j in client.get("/jobs").json()] == [job["id"]]
    res = client.patch(f"/jobs/{job['id']}", json={"title": "Backend Engineer"})
    assert res.json()["title"] == "Backend Engineer"
    assert client.delete(f"/jobs/{job['id']}").status_code == 204
    assert client.get(f"/jobs/{job['id']}").status_code == 404


def test_job_validation(client):
    assert client.post("/jobs", json={"title": "", "description": "x"}).status_code == 422
    bad = {**JOB, "education_level": "wizard"}
    assert client.post("/jobs", json=bad).status_code == 422


def test_skills_inferred_from_description(client):
    res = client.post("/jobs", json={"title": "Data", "description": "Pandas, SQL and Tableau"})
    assert res.json()["effective_skills"] == ["sql", "pandas", "tableau"]


def test_upload_scores_and_ranks(client, job):
    res = _upload(client, job["id"], [
        ("strong.pdf", make_pdf(STRONG_RESUME), "application/pdf"),
        ("weak.docx", make_docx(WEAK_RESUME), "application/octet-stream"),
    ])
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["errors"] == []
    assert len(body["created"]) == 2

    ranked = client.get(f"/jobs/{job['id']}/candidates").json()
    strong, weak = ranked
    assert strong["filename"] == "strong.pdf"
    assert strong["name"] == "Jane Doe"
    assert strong["score"] > weak["score"]
    assert strong["skill_score"] == 100
    assert strong["experience_score"] == 100
    assert strong["education_score"] == 100
    assert strong["match_level"] in ("Strong", "Moderate")
    assert weak["match_level"] == "Weak"
    assert set(weak["missing_skills"]) == set(job["effective_skills"])
    assert any("Matched 6 of 6" in e for e in strong["explanation"])

    detail = client.get(f"/candidates/{strong['id']}").json()
    assert "FastAPI" in detail["resume_text"]
    assert client.get(f"/candidates/{strong['id']}/resume").content.startswith(b"%PDF")


def test_upload_rejections(client, job):
    res = _upload(client, job["id"], [
        ("evil.exe", b"MZ...", "application/octet-stream"),
        ("fake.pdf", b"not a pdf", "application/pdf"),
        ("empty.txt", b"", "text/plain"),
        ("big.txt", b"a" * (1024 * 1024 + 1), "text/plain"),
        ("../../escape.txt", STRONG_RESUME.encode(), "text/plain"),
        ("dupe.txt", STRONG_RESUME.encode(), "text/plain"),
    ])
    body = res.json()
    errors = {e["filename"]: e["error"] for e in body["errors"]}
    assert "Unsupported" in errors["evil.exe"]
    assert "does not look like" in errors["fake.pdf"]
    assert "empty" in errors["empty.txt"]
    assert "limit" in errors["big.txt"]
    assert "Duplicate" in errors["dupe.txt"]
    # Path components are stripped from the stored display name.
    assert [c["filename"] for c in body["created"]] == ["escape.txt"]


def test_filters_status_and_export(client, job):
    _upload(client, job["id"], [
        ("strong.txt", STRONG_RESUME.encode(), "text/plain"),
        ("weak.txt", WEAK_RESUME.encode(), "text/plain"),
    ])
    url = f"/jobs/{job['id']}/candidates"
    all_c = client.get(url).json()
    strong_id, weak_id = all_c[0]["id"], all_c[1]["id"]

    assert [c["id"] for c in client.get(url, params={"skills": "docker,AWS"}).json()] == [strong_id]
    assert [c["id"] for c in client.get(url, params={"search": "photoshop"}).json()] == [weak_id]
    assert [c["id"] for c in client.get(url, params={"sort": "score"}).json()] == [weak_id, strong_id]

    res = client.post("/candidates/bulk-status", json={"ids": [strong_id], "status": "shortlisted"})
    assert res.json() == {"updated": 1}
    shortlisted = client.get(url, params={"status": "shortlisted"}).json()
    assert [c["id"] for c in shortlisted] == [strong_id]

    res = client.patch(f"/candidates/{weak_id}", json={"status": "rejected", "notes": "No fit"})
    assert res.json()["status"] == "rejected" and res.json()["notes"] == "No fit"

    csv_text = client.get(f"{url}/export").text
    lines = csv_text.strip().splitlines()
    assert lines[0].startswith("rank,name,email")
    assert len(lines) == 3 and "Jane Doe" in lines[1]

    jobs = client.get("/jobs").json()
    assert jobs[0]["candidate_count"] == 2 and jobs[0]["shortlisted_count"] == 1


def test_rescore_on_job_update(client, job):
    _upload(client, job["id"], [("s.txt", STRONG_RESUME.encode(), "text/plain")])
    cand = client.get(f"/jobs/{job['id']}/candidates").json()[0]
    assert cand["skill_score"] == 100
    client.patch(f"/jobs/{job['id']}", json={"required_skills": ["Python", "Rust"]})
    cand = client.get(f"/candidates/{cand['id']}").json()
    assert cand["skill_score"] == 50
    assert cand["missing_skills"] == ["rust"]


def test_analytics(client, job):
    _upload(client, job["id"], [
        ("s.txt", STRONG_RESUME.encode(), "text/plain"),
        ("w.txt", WEAK_RESUME.encode(), "text/plain"),
    ])
    data = client.get("/analytics", params={"job_id": job["id"]}).json()
    assert data["total_candidates"] == 2
    assert data["funnel"][0] == {"stage": "Applied", "count": 2}
    assert sum(b["count"] for b in data["score_distribution"]) == 2
    assert data["top_missing_skills"][0]["count"] >= 1
    assert client.get("/analytics").json()["total_jobs"] == 1


def test_quick_score(client):
    res = client.post(
        "/score",
        files={"file": ("r.docx", make_docx(STRONG_RESUME))},
        data={"job_desc": JOB["description"], "required_skills": "python, rust"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["matched_skills"] == ["python"] and body["missing_skills"] == ["rust"]
    assert 0 <= body["score"] <= 100

    bad = client.post("/score", files={"file": ("r.png", b"x")}, data={"job_desc": "x"})
    assert bad.status_code == 400


def test_delete_candidate_removes_file(client, job):
    from pathlib import Path

    from app.config import get_settings

    _upload(client, job["id"], [("s.txt", STRONG_RESUME.encode(), "text/plain")])
    cand = client.get(f"/jobs/{job['id']}/candidates").json()[0]
    files_before = list(Path(get_settings().upload_dir).iterdir())
    assert client.delete(f"/candidates/{cand['id']}").status_code == 204
    assert len(list(Path(get_settings().upload_dir).iterdir())) == len(files_before) - 1
