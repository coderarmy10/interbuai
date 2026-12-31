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
    assert b"Question bank" in page.data and first["prompt"].encode() not in page.data
    assert b'data-browser-mode="interview"' in page.data
    detail = {"coaching":"Your answer addresses Python iterators. Add how StopIteration works.",
              "criteria": dict.fromkeys(ai.CRITERIA, 10)}
    next_q = {"topic":"Stacks","prompt":"Explain a stack.","hint":"Think LIFO.","sample":"Last in, first out."}
    response = post(client, path, {"question_id":question_id(page),"body":"Iterators use iter and next.",
                 "browser_feedback":json.dumps(detail),"browser_question":json.dumps(next_q)})
    assert response.location == path
    assert next_q["prompt"].encode() not in client.get(path).data
    with app.app_context():
        assert db().execute("SELECT consent FROM interviews").fetchone()[0] == 2
        row = db().execute("SELECT score,source,detail FROM feedback").fetchone()
        assert row["score"] < 10 and row["source"] == "AI coaching + rubric score"
        assert json.loads(row["detail"])["rubric_version"] == 5
    response = post(client, path, {"question_id":question_id(client.get(path)), "body":"Hash tables use hashing.",
                                   "browser_feedback":json.dumps({"coaching":"Your answer explains"})})
    assert response.location == path
    assert b"Rubric feedback" in client.get(path).data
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


def test_hybrid_coaching_independent_of_optional_score_and_question(app, client, monkeypatch):
    register(client)
    app.config["OPENAI_API_KEY"] = "fake-key-must-not-be-used"

    def no_paid_request(*args, **kwargs):
        raise AssertionError("Hybrid mode must not call paid API")

    monkeypatch.setattr(ai.urllib.request, "urlopen", no_paid_request)
    path = setup(client, browser_ai="yes", consent="yes")
    page = client.get(path)
    assert b"Question bank" in page.data
    assert b"up to 10 seconds" in page.data
    assert b"sample" in page.data
    first_coaching = "Your answer should explain Python iterators. Add a practical example using next."
    first_answer = "Python iterators use iter and next to produce items lazily."
    with app.app_context():
        question = json.loads(db().execute("SELECT content FROM questions").fetchone()[0])
        expected_detail, _ = ai.evaluate_answer(question, first_answer, "", "Technical", 2)
        expected_score = round(sum(expected_detail["criteria"].values()) / 5, 1)

    # Usable prose survives; model numbers are never used.
    assert post(client, path, {
        "question_id": question_id(page), "body": first_answer, "action": "submit",
        "browser_feedback": json.dumps({"coaching": first_coaching,
                                          "criteria": dict.fromkeys(ai.CRITERIA, 99)})
    }).location == path
    next_page = client.get(path)
    assert b"Question bank" in next_page.data
    assert b"Previous answer: AI coaching + rubric score" in next_page.data
    with app.app_context():
        row = db().execute("SELECT score,source,detail FROM feedback").fetchone()
        assert row["source"] == "AI coaching + rubric score"
        assert row["score"] == expected_score
        assert json.loads(row["detail"])["coaching"] == first_coaching

    # Even valid model scores and candidate questions are ignored.
    next_question = {"topic": "Complexity", "prompt": "How can constant time lookup be achieved?",
                     "hint": "Think about hashing.", "sample": "Hash maps provide expected constant-time access."}
    assert post(client, path, {
        "question_id": question_id(next_page), "body": "A hash map stores key-value pairs.", "action": "submit",
        "browser_feedback": json.dumps({"coaching": "Correct. Mention what happens when two keys collide.",
                                          "criteria": dict.fromkeys(ai.CRITERIA, 6)}),
        "browser_question": json.dumps(next_question)
    }).location == path
    page = client.get(path)
    assert b"Previous answer: AI coaching + rubric score" in page.data
    assert next_question["prompt"].encode() not in page.data
    assert b"Question bank" in page.data

    # No model output must not masquerade as AI coaching.
    assert post(client, path, {"question_id": question_id(page), "body": "Hashing provides fast lookup.",
                                "action": "submit"}).location == path
    page = client.get(path)
    assert b"Previous answer: Rubric feedback" in page.data
    assert b"Question bank" in page.data
    for _ in range(2):
        assert post(client, path, {"question_id":question_id(client.get(path)),
                                   "action":"skip"}).location == path
    result_path = client.get(path).location
    result = client.get(result_path)
    assert result.status_code == 200
    assert b"Browser AI coaching" in result.data
    assert first_coaching.encode() in result.data
    assert b"Concept-based practice score" in result.data
    assert b"Concept coverage" in result.data
    assert b"AI practice score" not in result.data
    pdf = client.get(result_path + "/pdf")
    with pymupdf.open(stream=pdf.data, filetype="pdf") as document:
        text = " ".join(page.get_text() for page in document)
        assert "Browser AI coaching" in text
        assert "AI coaching + rubric score" in text


def test_hybrid_coaching_rejects_invalid_payload():
    fallback = {"criteria": dict.fromkeys(ai.CRITERIA, 2),
                "strengths": ["Demo"], "weaknesses": ["Demo"], "suggestions": ["Practice"],
                "sample": "Sample", "concepts": "Concept", "complexity": "Not applicable."}
    for raw in (None, "not JSON", "[]", '{"coaching":"short"}',
                json.dumps({"coaching":"This is valid text but includes an unexpected field.","unknown":1}),
                json.dumps({"coaching":"This text has a bad control character.\x00"})):
        assert ai.browser_coaching(raw, fallback) == (fallback, "Rubric feedback")
    for scores in (None, {}, dict.fromkeys(ai.CRITERIA, True), dict.fromkeys(ai.CRITERIA, -1),
                   dict.fromkeys(ai.CRITERIA, float("nan")), dict.fromkeys(ai.CRITERIA, 10)):
        detail, source = ai.browser_coaching(json.dumps({"coaching":"Review which example shows the key idea.",
                                                        "criteria": scores}), fallback)
        assert source == "AI coaching + rubric score"
        assert detail["criteria"] == fallback["criteria"]
        assert "coaching" not in fallback


def test_saved_v4_history_remains_readable(app, client):
    register(client)
    path = setup(client, browser_ai="yes")
    for position in range(5):
        page = client.get(path)
        post(client,path,{"question_id": question_id(page), "body":"A practice answer about a hash table."})
    result = client.get(path).location
    with app.app_context():
        row = db().execute("SELECT answer_id, detail FROM feedback ORDER BY answer_id LIMIT 1").fetchone()
        detail = json.loads(row["detail"])
        detail.pop("rubric_version")
        detail["coaching"] = "Legacy saved coaching from V4."
        db().execute("UPDATE feedback SET source=?,detail=? WHERE answer_id=?",
                     ("AI coaching + demo score",json.dumps(detail),row["answer_id"]))
        db().commit()
    response = client.get(result)
    assert response.status_code == 200
    assert b"AI coaching + demo score" in response.data
    assert b"Rule-based demo score" in response.data
    assert b"Legacy saved coaching from V4" in response.data
    assert client.get(result + "/pdf").status_code == 200


def test_setup_removes_openai_consent_and_ignores_forged_choice(app, client, monkeypatch):
    register(client)
    app.config["OPENAI_API_KEY"] = "never-send-interviews"
    app.jinja_env.globals["ai_enabled"] = True
    def no_request(*args, **kwargs):
        raise AssertionError("Retired interview mode must not call OpenAI")
    monkeypatch.setattr(ai.urllib.request, "urlopen", no_request)
    page=client.get("/setup")
    assert b"Allow OpenAI" not in page.data
    assert b'name="consent"' not in page.data
    assert b"Quick scoring is the default" in page.data
    path=setup(client, consent="yes")
    with app.app_context():
        assert db().execute("SELECT consent FROM interviews").fetchone()[0] == 0
    for position in range(5):
        page=client.get(path)
        assert b"Question bank" in page.data
        assert b'data-browser-mode="interview"' not in page.data
        assert post(client,path,{"question_id":question_id(page),"body":"I use iterators and tests."}).location==path
    result=client.get(client.get(path).location)
    assert b"Rubric feedback" in result.data
    assert b"Practice summary" in result.data


def test_old_unfinished_openai_interview_uses_quick_rubric(app, client, monkeypatch):
    register(client)
    path=setup(client)
    with app.app_context():
        db().execute("UPDATE interviews SET consent=1")
        db().commit()
    app.config["OPENAI_API_KEY"]="never-send-interviews"
    def no_request(*args, **kwargs):
        raise AssertionError("Retired interview must not make an API request")
    monkeypatch.setattr(ai.urllib.request,"urlopen",no_request)
    for i in range(5):
        page=client.get(path)
        assert b'data-browser-mode="interview"' not in page.data
        assert post(client,path,{"question_id":question_id(page),"body":"Use a clear interface."}).location==path
    assert b"Practice summary" in client.get(client.get(path).location).data
    with app.app_context():
        assert db().execute("SELECT consent FROM interviews").fetchone()[0] == 1
        assert db().execute("SELECT COUNT(*) FROM feedback WHERE source='Rubric feedback'").fetchone()[0]==5
