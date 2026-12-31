"""Application factory and browser routes."""
import hmac
import json
import os
import re
import secrets
import textwrap
import time
from collections import defaultdict
from pathlib import Path

import pymupdf
from dotenv import load_dotenv
from flask import (
    Flask, abort, flash, redirect, render_template, request, session, url_for,
)
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

import ai
from catalog import DIFFICULTIES, KINDS, LANGUAGES, LEVELS, ROLES
from db import User, close_db, db, init_db, integrity_errors

MAX_PDF = 3 * 1024 * 1024
login = LoginManager()
login.login_view = "signin"


@login.user_loader
def load_user(user_id):
    row = db().execute("SELECT * FROM users WHERE id = ?", (int(user_id),)).fetchone()
    return User(row) if row else None


def json_text(value):
    return json.dumps(value, ensure_ascii=False)


def own_interview(interview_id):
    row = db().execute("SELECT * FROM interviews WHERE id=? AND user_id=?",
                       (interview_id, current_user.id)).fetchone()
    if row is None:
        abort(404)
    return row


def results(interview_id):
    rows = db().execute("""
        SELECT q.position, q.content, q.source AS question_source, a.body, a.language,
               f.score, f.detail, f.source
        FROM questions q JOIN answers a ON a.question_id=q.id
        JOIN feedback f ON f.answer_id=a.id WHERE q.interview_id=? ORDER BY q.position
    """, (interview_id,))
    return [{**row, "question": json.loads(row["content"]), "feedback": json.loads(row["detail"])}
            for row in rows]


def topic_averages(entries):
    grouped = defaultdict(list)
    for entry in entries:
        grouped[entry["question"]["topic"]].append(entry["score"])
    return {topic: round(sum(scores) / len(scores), 1) for topic, scores in grouped.items()}


def create_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    instance_path = Path("/tmp/interviewai") if os.getenv("VERCEL") else Path(app.instance_path)
    instance_path.mkdir(parents=True, exist_ok=True)
    production = bool(os.getenv("VERCEL")) or os.getenv("COOKIE_SECURE") == "1"
    app.config.update(
        DATABASE=str(instance_path / "interviewai.sqlite"),
        DATABASE_URL=os.getenv("DATABASE_URL"),
        SECRET_KEY=os.getenv("SECRET_KEY"), OPENAI_API_KEY=os.getenv("OPENAI_API_KEY", ""),
        OPENAI_MODEL=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), SESSION_COOKIE_SECURE=production,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=MAX_PDF + 65536,
        PERMANENT_SESSION_LIFETIME=28800,
    )
    if config:
        app.config.update(config)
        if "DATABASE" in config and "DATABASE_URL" not in config:
            app.config["DATABASE_URL"] = None
    if not app.secret_key:
        if production:
            raise RuntimeError("SECRET_KEY is required when COOKIE_SECURE=1")
        app.secret_key = secrets.token_hex(32)

    if os.getenv("VERCEL") and not app.config.get("DATABASE_URL"):
        raise RuntimeError("DATABASE_URL is required on Vercel")

    login.init_app(app)
    app.teardown_appcontext(close_db)
    app.cli.command("init-db")(init_db)
    with app.app_context():
        init_db()

    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    app.jinja_env.globals.update(csrf_token=csrf_token, ai_enabled=bool(app.config["OPENAI_API_KEY"]))

    @app.before_request
    def protect_post():
        if request.method == "POST":
            expected = session.get("csrf")
            supplied = request.form.get("csrf", "")
            if not expected or not supplied.isascii() or not hmac.compare_digest(expected, supplied):
                abort(400, "The form expired. Reload the page and try again.")

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        # Browser inference loads version-pinned JavaScript and public model assets.
        # Leave the stricter existing policy on every other page.
        browser_runtime = request.endpoint in ("setup", "interview") or (
            request.endpoint == "static" and request.view_args
            and request.view_args.get("filename") == "browser-ai-worker.js"
        )
        script_policy = "script-src 'self' https://cdn.jsdelivr.net"
        if browser_runtime:
            script_policy += " 'wasm-unsafe-eval'"
        model_policy = (
            "worker-src 'self'; connect-src 'self' https://cdn.jsdelivr.net "
            "https://huggingface.co https://*.huggingface.co https://*.hf.co "
            "https://*.xethub.hf.co https://raw.githubusercontent.com "
            "https://github.com https://*.githubusercontent.com; "
        ) if browser_runtime else ""
        response.headers["Content-Security-Policy"] = (
            f"default-src 'self'; {script_policy}; style-src 'self'; "
            + model_policy
            + "img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(413)
    @app.errorhandler(400)
    @app.errorhandler(404)
    def display_error(error):
        description = "Upload a PDF that is 3 MiB or smaller." if error.code == 413 else error.description
        return render_template("error.html", title=str(error.code), description=description), error.code

    @app.get("/")
    def landing():
        return render_template("landing.html")

    @app.route("/register", methods=["GET", "POST"])
    @app.route("/login", methods=["GET", "POST"])
    def signin():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        register = request.path == "/register"
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if len(password) > 128 or len(email) > 254:
                flash("Check the email and password lengths.", "error")
            elif register:
                if not 2 <= len(name) <= 80 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(password) < 10:
                    flash("Enter a name, valid email, and password of at least 10 characters.", "error")
                else:
                    try:
                        with db() as connection:
                            user_id = connection.execute(
                                "INSERT INTO users(name,email,password_hash) VALUES(?,?,?) RETURNING id",
                                (name, email, generate_password_hash(password))
                            ).fetchone()["id"]
                    except integrity_errors():
                        flash("Unable to register with this email. Try signing in.", "error")
                    else:
                        return start_session(load_user(user_id))
            else:
                row = db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
                if row and check_password_hash(row["password_hash"], password):
                    return start_session(User(row))
                flash("Email or password is incorrect.", "error")
        return render_template("auth.html", register=register)

    def start_session(user):
        session.clear()
        session.permanent = True
        login_user(user)
        return redirect(url_for("dashboard"))

    @app.post("/logout")
    @login_required
    def logout():
        logout_user()
        session.clear()
        return redirect(url_for("landing"))

    def history_rows():
        return db().execute("""
            SELECT i.*, p.score FROM interviews i LEFT JOIN performance_reports p ON p.interview_id=i.id
            WHERE user_id=? ORDER BY i.created_at DESC, i.id DESC
        """, (current_user.id,)).fetchall()

    @app.get("/dashboard")
    @login_required
    def dashboard():
        rows = history_rows()
        completed = [row for row in rows if row["score"] is not None]
        average = round(sum(row["score"] for row in completed) / len(completed), 1) if completed else None
        topics = topic_averages([entry for row in completed for entry in results(row["id"])])
        ordered = sorted(topics, key=topics.get)
        latest = db().execute("SELECT summary FROM performance_reports WHERE interview_id=?",
                              (completed[0]["id"],)).fetchone() if completed else None
        roadmap = json.loads(latest["summary"])["roadmap"] if latest else ai.create_roadmap([])
        return render_template("dashboard.html", rows=rows[:5], completed=completed, average=average,
                               topics=topics, weak=ordered[:3], strong=ordered[::-1][:3], roadmap=roadmap)

    @app.route("/resume", methods=["GET", "POST"])
    @login_required
    def resume():
        if request.method == "POST":
            upload = request.files.get("resume")
            if not upload or not upload.filename.lower().endswith(".pdf"):
                abort(400, "Choose a PDF file.")
            data = upload.stream.read(MAX_PDF + 1)
            if len(data) > MAX_PDF:
                abort(413)
            if not data.startswith(b"%PDF-"):
                abort(400, "The file is missing a PDF header.")
            try:
                with pymupdf.open(stream=data, filetype="pdf") as document:
                    if not document.is_pdf or document.needs_pass or not 1 <= len(document) <= 12:
                        abort(400, "Use an unlocked PDF with 1–12 pages.")
                    content = "\n".join(page.get_text()[:6000] for page in document)[:16000].strip()
            except (RuntimeError, ValueError):
                abort(400, "Unable to read this PDF.")
            if not content:
                abort(400, "This PDF has no extractable text. Export a text-based PDF.")
            analysis, source = ai.analyze_resume(content, request.form.get("consent") == "yes")
            with db() as connection:
                connection.execute("""INSERT INTO resumes(user_id,analysis,source) VALUES(?,?,?)
                    ON CONFLICT(user_id) DO UPDATE SET analysis=excluded.analysis, source=excluded.source""",
                                   (current_user.id, json_text(analysis), source))
            flash("Resume analysis saved.", "success")
            return redirect(url_for("resume"))
        saved = db().execute("SELECT * FROM resumes WHERE user_id=?", (current_user.id,)).fetchone()
        return render_template("resume.html", saved=saved, analysis=json.loads(saved["analysis"]) if saved else None)

    @app.post("/resume/delete")
    @login_required
    def delete_resume():
        with db() as connection:
            connection.execute("DELETE FROM resumes WHERE user_id=?", (current_user.id,))
        flash("Saved resume analysis deleted.", "success")
        return redirect(url_for("resume"))

    @app.route("/setup", methods=["GET", "POST"])
    @login_required
    def setup():
        options = {"role": ROLES, "level": LEVELS, "difficulty": DIFFICULTIES,
                   "kind": KINDS, "total": ("5", "10", "15")}
        saved = db().execute("SELECT id, analysis FROM resumes WHERE user_id=?", (current_user.id,)).fetchone()
        if request.method == "POST":
            settings = {key: request.form.get(key) for key in options}
            if any(value not in options[key] for key, value in settings.items()):
                abort(400, "Choose one of the listed options for each setting.")
            # 0 = demo, 1 = OpenAI (consent), 2 = local browser AI.
            # Browser mode must never make a paid API call.
            settings["consent"] = 2 if request.form.get("browser_ai") == "yes" else int(
                request.form.get("consent") == "yes" and bool(app.config["OPENAI_API_KEY"])
            )
            resume_context = json.loads(saved["analysis"]) if saved and request.form.get("use_resume") == "yes" else None
            content, source = ai.generate_question(settings, 1, resume_context)
            if settings["consent"] == 2:
                source = "Question bank"
            with db() as connection:
                connection.execute("BEGIN IMMEDIATE")
                linked_resume = connection.execute("SELECT id FROM resumes WHERE id=? AND user_id=?",
                                                   (saved["id"], current_user.id)).fetchone() if resume_context else None
                interview_id = connection.execute("""
                    INSERT INTO interviews(user_id,role,level,difficulty,kind,total,consent,resume_id,created_at)
                    VALUES(?,?,?,?,?,?,?,?,?) RETURNING id
                """, (current_user.id, settings["role"], settings["level"], settings["difficulty"], settings["kind"], int(settings["total"]), int(settings["consent"]), linked_resume["id"] if linked_resume else None, int(time.time()))).fetchone()["id"]
                insert_question(connection, interview_id, 1, content, source)
            return redirect(url_for("interview", interview_id=interview_id))
        return render_template("setup.html", options=options, saved=saved,
                               browser_skills=json.loads(saved["analysis"]).get("skills", []) if saved else [])

    @app.route("/interview/<int:interview_id>", methods=["GET", "POST"])
    @login_required
    def interview(interview_id):
        state = own_interview(interview_id)
        if state["completed_at"] is not None:
            return redirect(url_for("result", interview_id=interview_id))
        question = db().execute(
            "SELECT * FROM questions WHERE interview_id=? ORDER BY position DESC LIMIT 1",
            (interview_id,)
        ).fetchone()
        content = json.loads(question["content"])
        if request.method == "GET":
            previous_feedback = db().execute("""
                SELECT f.source FROM questions q
                JOIN answers a ON a.question_id=q.id
                JOIN feedback f ON f.answer_id=a.id
                WHERE q.interview_id=? AND q.position < ?
                ORDER BY q.position DESC LIMIT 1
            """, (interview_id, question["position"])).fetchone()
            return render_template("interview.html", state=state, question=question, content=content,
                                   languages=LANGUAGES,
                                   previous_feedback=previous_feedback["source"] if previous_feedback else None)
        if request.form.get("question_id") != str(question["id"]):
            return redirect(url_for("interview", interview_id=interview_id))
        skipped = request.form.get("action") == "skip"
        body = "" if skipped else request.form.get("body", "").strip()
        language = request.form.get("language", "") if state["kind"] == "Coding" else ""
        if (not skipped and not body) or len(body) > 8000 or (state["kind"] == "Coding" and language not in LANGUAGES):
            flash("Enter an answer of up to 8,000 characters or use Skip.", "error")
            return render_template("interview.html", state=state, question=question, content=content,
                                   languages=LANGUAGES, draft=body[:8000], selected_language=language), 400
        detail, source = ai.evaluate_answer(content, body, language, state["kind"], state["consent"], skipped,
                                            curated=question["source"] in ("Demo", "Question bank", "Demo fallback"))
        if state["consent"] == 2 and not skipped:
            detail, source = ai.browser_coaching(request.form.get("browser_feedback"), detail, content, body)
        score = round(sum(detail["criteria"].values()) / len(ai.CRITERIA), 1)
        position = question["position"]
        entries = results(interview_id)
        if position < state["total"]:
            used = [entry["question"]["prompt"] for entry in entries] + [content["prompt"]]
            if skipped or (position + 1) % 3:
                resume_context = None
                if state["resume_id"] and (position + 1) % 3 == 2:
                    saved = db().execute("SELECT analysis FROM resumes WHERE id=? AND user_id=?",
                                         (state["resume_id"], current_user.id)).fetchone()
                    resume_context = json.loads(saved["analysis"]) if saved else None
                next_question, next_source = ai.generate_question(state, position + 1, resume_context, used=used)
            else:
                previous = {"question": content["prompt"], "answer": body}
                next_question, next_source = ai.generate_follow_up(state, position + 1, previous, used)
            if state["consent"] == 2:
                # Use authored questions with matching rubric concepts. No hallucinated
                # question/sample pairs or model-generated numbers.
                next_source = "Question bank"
        else:
            entries.append({"question": content, "score": score})
            overall = round(sum(entry["score"] for entry in entries) * 10 / state["total"], 1)
            summary, report_source = ai.generate_personalized_feedback(overall, topic_averages(entries), state["consent"])
            if state["consent"] == 2:
                report_source = "Practice summary"
        try:
            with db() as connection:
                answer_id = connection.execute("INSERT INTO answers(question_id,body,language,skipped) VALUES(?,?,?,?) RETURNING id",
                                               (question["id"], body, language, int(skipped))).fetchone()["id"]
                connection.execute("INSERT INTO feedback VALUES(?,?,?,?)",
                                   (answer_id, score, json_text(detail), source))
                if position < state["total"]:
                    insert_question(connection, interview_id, position + 1, next_question, next_source)
                else:
                    connection.execute("INSERT INTO performance_reports VALUES(?,?,?,?)",
                                       (interview_id, overall, json_text(summary), report_source))
                    connection.execute("UPDATE interviews SET completed_at=? WHERE id=?", (int(time.time()), interview_id))
        except integrity_errors():
            # A second submit or a concurrent deletion may win while AI is responding.
            if not db().execute("SELECT 1 FROM interviews WHERE id=?", (interview_id,)).fetchone():
                abort(404)
            if not db().execute("SELECT 1 FROM answers WHERE question_id=?", (question["id"],)).fetchone():
                raise
        return redirect(url_for("interview", interview_id=interview_id))

    @app.get("/history")
    @login_required
    def history():
        return render_template("history.html", rows=history_rows())

    @app.post("/history/<int:interview_id>/delete")
    @login_required
    def delete_interview(interview_id):
        own_interview(interview_id)
        with db() as connection:
            connection.execute("DELETE FROM interviews WHERE id=? AND user_id=?", (interview_id, current_user.id))
        flash("Interview and associated report deleted.", "success")
        return redirect(url_for("history"))

    @app.get("/result/<int:interview_id>")
    @login_required
    def result(interview_id):
        state, report = completed_report(interview_id)
        return render_template("result.html", state=state, report=report, summary=json.loads(report["summary"]),
                               entries=results(interview_id))

    def completed_report(interview_id):
        state = own_interview(interview_id)
        report = db().execute("SELECT * FROM performance_reports WHERE interview_id=?", (interview_id,)).fetchone()
        if not report:
            abort(404, "Finish this interview to view its report.")
        return state, report

    @app.get("/result/<int:interview_id>/pdf")
    @login_required
    def pdf_report(interview_id):
        state, report = completed_report(interview_id)
        summary = json.loads(report["summary"])
        lines = ["InterviewAI practice report", f"{state['role']} / {state['kind']} / {state['difficulty']}",
                 f"Overall score: {report['score']:g}/100 ({report['source']})",
                 "Approximate practice feedback. This score has no role in hiring decisions.", "",
                 summary["overview"], "", "Preparation roadmap", *summary["roadmap"]]
        for entry in results(interview_id):
            lines.extend(["", f"Q{entry['position']} • {entry['question']['topic']} — {entry['score']:g}/10 [{entry['source']}]",
                          entry["question"]["prompt"]])
            if entry["feedback"].get("coaching"):
                lines.extend(["Browser AI coaching (unverified):", entry["feedback"]["coaching"],
                              "Practice checklist:"])
            if entry["feedback"].get("rubric_version") == 5:
                lines.append("Concept-based practice score (not verified correctness).")
                for label, number in entry["feedback"]["criteria"].items():
                    if label == "Technical accuracy":
                        label = "Concept coverage" if state["kind"] in ("Technical", "Coding") else "Answer structure"
                    lines.append(f"{label}: {number}/10")
                lines.extend(entry["feedback"]["strengths"] + entry["feedback"]["weaknesses"])
            lines.extend(entry["feedback"]["suggestions"])
            lines.extend(["Sample answer:", entry["feedback"]["sample"]])
        return build_pdf(lines), 200, {"Content-Type": "application/pdf",
                                       "Content-Disposition": 'attachment; filename="InterviewAI-report.pdf"'}

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if not 2 <= len(name) <= 80:
                abort(400, "Enter a name between 2 and 80 characters.")
            with db() as connection:
                connection.execute("UPDATE users SET name=? WHERE id=?", (name, current_user.id))
            flash("Profile updated.", "success")
            return redirect(url_for("profile"))
        return render_template("profile.html")

    @app.template_filter("date")
    def format_date(timestamp):
        return time.strftime("%d %b %Y", time.gmtime(timestamp))

    return app


def insert_question(connection, interview_id, position, content, source):
    connection.execute("INSERT INTO questions(interview_id,position,content,source) VALUES(?,?,?,?)",
                       (interview_id, position, json_text(content), source))


def build_pdf(lines):
    with pymupdf.open() as document:
        page = document.new_page()
        y = 55
        for line in lines:
            for part in textwrap.wrap(line, width=84) or [""]:
                if y > page.rect.height - 55:
                    page = document.new_page()
                    y = 55
                # Built-in PDF fonts use a limited character set.
                visible = part.replace("—", "-").replace("•", "-").encode("cp1252", "replace").decode("cp1252")
                page.insert_text((48, y), visible, fontsize=11)
                y += 17
        return document.tobytes(garbage=4, deflate=True)


app = create_app()

if __name__ == "__main__":
    app.run(debug=False)
