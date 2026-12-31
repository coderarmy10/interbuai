import io
import json
import re
from urllib.error import HTTPError

import pymupdf
import pytest

import ai
from app import create_app
from catalog import KINDS, ROLES
from db import db


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.sqlite"),
                       "SECRET_KEY": "testing-only", "OPENAI_API_KEY": ""})


@pytest.fixture
def client(app):
    return app.test_client()


def post(client, path, data=None, follow=False):
    with client.session_transaction() as state:
        token = state.get("csrf")
    if token is None:
        client.get("/register", follow_redirects=True)
        with client.session_transaction() as state:
            token = state["csrf"]
    return client.post(path, data={"csrf": token, **(data or {})}, follow_redirects=follow)


def register(client, email="student@example.test"):
    response = post(client, "/register", {"name": "Demo Student", "email": email,
                                           "password": "test-password!"})
    assert response.location == "/dashboard"


def setup(client, kind="Technical", total=5, **extra):
    response = post(client, "/setup", {"role": "Python Developer", "level": "Fresher",
                    "difficulty": "Medium", "kind": kind, "total": str(total), **extra})
    assert response.status_code == 302
    return response.location


def question_id(response):
    return re.search(rb'name="question_id" value="(\d+)"', response.data)[1].decode()


def example_pdf():
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((40, 50), "Skills\nPython and SQL\nEducation\nB.Tech CSE\nProjects\nInterview Coach")
        return document.tobytes()


def test_account_csrf_and_profile(app, client):
    assert client.get("/dashboard").location.startswith("/login")
    assert client.post("/register", data={}).status_code == 400
    register(client)
    for page in ("/dashboard", "/profile", "/resume", "/setup", "/history", "/"):
        assert client.get(page).status_code == 200
    assert post(client, "/profile", {"name": "Updated Student"}).status_code == 302
    assert b"Updated Student" in client.get("/profile").data
    with app.app_context():
        row = db().execute("SELECT password_hash FROM users").fetchone()
        assert row["password_hash"].startswith("scrypt:")
    assert post(client, "/logout").location == "/"
    assert client.get("/profile").status_code == 302
    assert b"incorrect" in post(client, "/login", {"email": "student@example.test", "password": "wrong"}).data
    assert post(client, "/login", {"email": "student@example.test", "password": "test-password!"}).location == "/dashboard"


@pytest.mark.parametrize(("kind", "total"), [("Technical", 5), ("Coding", 10), ("HR", 15), ("Behavioral", 5)])
def test_full_interview(app, client, kind, total):
    register(client)
    path = setup(client, kind, total)
    interview_id = int(path.rsplit("/", 1)[1])
    for position in range(1, total + 1):
        page = client.get(path)
        assert f"Question {position} of {total}".encode() in page.data
        answer = {"question_id": question_id(page), "body": "I use tests and measure the runtime.",
                  "language": "Python", "action": "skip" if position == total else "submit"}
        assert post(client, path, answer).location == path
        if position < total:
            assert post(client, path, answer).location == path
    result = client.get(path).location
    assert result == f"/result/{interview_id}"
    assert b"Question feedback" in client.get(result).data
    pdf = client.get(result + "/pdf")
    assert pdf.content_type == "application/pdf"
    with pymupdf.open(stream=pdf.data, filetype="pdf") as report:
        assert "InterviewAI practice report" in report[0].get_text()
    assert b"topic-chart" in client.get("/dashboard").data
    with app.app_context():
        assert db().execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == total
        assert db().execute("SELECT score FROM feedback WHERE source='Skipped'").fetchone()[0] == 0
    assert post(client, f"/history/{interview_id}/delete").status_code == 302
    assert client.get(result).status_code == 404
    with app.app_context():
        for table in ("questions", "answers", "feedback", "performance_reports"):
            assert db().execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0


def test_resume_and_private_access(app, client):
    register(client)
    assert post(client, "/resume", {"resume": (io.BytesIO(b"bad pdf"), "bad.pdf")}).status_code == 400
    assert post(client, "/resume", {"resume": (io.BytesIO(example_pdf()), "resume.pdf")}).status_code == 302
    page = client.get("/resume").data
    assert b"B.Tech CSE" in page and b"Python" in page
    path = setup(client, use_resume="yes")
    assert b"experience with Python" in client.get(path).data
    assert post(client, "/resume/delete").status_code == 302
    with app.app_context():
        assert db().execute("SELECT COUNT(*) FROM resumes").fetchone()[0] == 0
        assert db().execute("SELECT resume_id FROM interviews").fetchone()[0] is None
    stranger = app.test_client()
    register(stranger, "other@example.test")
    interview_id = path.rsplit("/", 1)[1]
    for private in (path, f"/result/{interview_id}", f"/result/{interview_id}/pdf"):
        assert stranger.get(private).status_code == 404
    assert post(stranger, f"/history/{interview_id}/delete").status_code == 404


def test_option_and_answer_validation(client):
    register(client)
    assert post(client, "/setup", {"role": "Unexpected"}).status_code == 400
    path = setup(client, "Coding")
    answer = {"question_id": question_id(client.get(path)), "body": "no execution", "language": "Ruby"}
    assert post(client, path, answer).status_code == 400
    answer.update(language="C++", body=" " * 12)
    assert post(client, path, answer).status_code == 400
    assert b"Question 1 of 5" in client.get(path).data


def test_ai_consent_validation_and_fallback(app, monkeypatch):
    app.config["OPENAI_API_KEY"] = "fake-key"
    content = {"topic": "Arrays", "prompt": "Explain arrays.", "hint": "Think indices.", "sample": "Indexed elements."}
    calls = []

    def fake_provider(request, timeout):
        calls.append(json.loads(request.data))
        output = {"output": [{"content": [{"type": "output_text", "text": json.dumps(content)}]}]}
        return io.BytesIO(json.dumps(output).encode())

    monkeypatch.setattr(ai.urllib.request, "urlopen", fake_provider)
    fallback = {"topic": "Demo"}
    with app.app_context():
        assert ai.generate("test", {}, ai.QUESTION, fallback, False) == (fallback, "Demo")
        assert not calls
        assert ai.generate("test", {"answer": "sample"}, ai.QUESTION, fallback, True) == (content, "OpenAI")
        assert calls[0]["store"] is False
        assert calls[0]["text"]["format"]["strict"] is True
        content["topic"] = []
        assert ai.generate("test", {}, ai.QUESTION, fallback, True) == (fallback, "Demo fallback")

        def limited(*args, **kwargs):
            raise HTTPError("https://example.test", 429, "rate limited", {}, None)

        monkeypatch.setattr(ai.urllib.request, "urlopen", limited)
        assert ai.generate("test", {}, ai.QUESTION, fallback, True) == (fallback, "Demo fallback")


def test_demo_catalog_covers_all_roles_and_modes(app):
    with app.app_context():
        for role in ROLES:
            for kind in KINDS:
                settings = {"role": role, "kind": kind, "difficulty": "Medium", "level": "Fresher", "consent": False}
                questions = [ai.generate_question(settings, position)[0] for position in range(1, 16)]
                assert len({question["prompt"] for question in questions}) == 15
                assert all(ai.valid(question, ai.QUESTION) for question in questions)


def test_browser_ai_session_and_fallback(app, client, monkeypatch):
    register(client)
    app.config["OPENAI_API_KEY"] = "fake-key-must-not-be-used"
    def no_paid_request(*args, **kwargs):
        raise AssertionError("Browser mode must not call paid API")
    monkeypatch.setattr(ai.urllib.request, "urlopen", no_paid_request)
    first = {"topic":"Arrays", "prompt":"Explain indexed access in arrays.",
             "hint":"Think about memory offsets.", "sample":"Indexing allows direct access."}
    path = setup(client, browser_ai="yes", consent="yes", browser_question=json.dumps(first))
    page = client.get(path)
    assert b"Browser AI" in page.data and first["prompt"].encode() in page.data
    assert b'data-browser-mode="interview"' in page.data
    detail = {"criteria": dict.fromkeys(ai.CRITERIA, 7), "strengths":["Correct"],
              "weaknesses":["Could add detail"], "suggestions":["Use an example"],
              "sample":"An index identifies an element.", "concepts":"Indexing", "complexity":"Not applicable."}
    next_q = {"topic":"Stacks","prompt":"Explain a stack.","hint":"Think LIFO.","sample":"Last in, first out."}
    response = post(client, path, {"question_id":question_id(page),"body":"Arrays support direct indexing.",
                 "browser_feedback":json.dumps(detail),"browser_question":json.dumps(next_q)})
    assert response.location == path
    assert next_q["prompt"].encode() in client.get(path).data
    with app.app_context():
        assert db().execute("SELECT consent FROM interviews").fetchone()[0] == 2
        row = db().execute("SELECT score,source FROM feedback").fetchone()
        assert row["score"] == 7 and row["source"] == "Browser AI"
    # Invalid scores and missing questions must yield demo fallback.
    detail["criteria"][ai.CRITERIA[0]] = 99
    response = post(client, path, {"question_id":question_id(client.get(path)), "body":"A stack is LIFO.",
                                  "browser_feedback":json.dumps(detail)})
    assert response.location == path
    assert b"Demo fallback" in client.get(path).data
    for i in range(3):
        assert post(client, path, {"question_id":question_id(client.get(path)), "action":"skip"}).location == path
    result = client.get(path)
    assert result.location.endswith("/result/1") or "/result/" in result.location
    assert b"Practice summary" in client.get(result.location).data
    assert b"unverified" in client.get(result.location).data


def test_browser_payload_ignored_in_demo_session(app, client):
    register(client)
    fake = {"topic":"Fake","prompt":"Fake question","hint":"Fake hint","sample":"Fake answer"}
    path = setup(client, browser_question=json.dumps(fake))
    assert b"Fake question" not in client.get(path).data
