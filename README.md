# InterviewAI – Smart Interview Preparation System

InterviewAI एक B.Tech CSE major project है। आप software development, data science, cybersecurity और दूसरे roles के लिए mock interview दे सकते हैं। App आपकी practice history, question-level feedback और revision roadmap दिखाता है।

## Windows पर चलाएँ

ZIP extract करें और PowerShell में उस folder तक जाएँ जिसमें `app.py` है। Python 3.11 या 3.12 इस्तेमाल करें।

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe init_db.py --sample
.\.venv\Scripts\python.exe -m flask --app app:create_app run
```

अब [http://127.0.0.1:5000](http://127.0.0.1:5000) खोलें। अपना account बनाइए या demo account से sign in करें। Demo email `demo@example.test` और password `LocalDemo123!` है। यह account local demonstration के लिए है।

### macOS और Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python init_db.py --sample
.venv/bin/python -m flask --app app:create_app run
```

### College demo का flow

1. **New interview** में role, experience, difficulty, type और question count चुनें। Software Developer और 5 questions से शुरू कर सकते हैं।
2. कुछ answers लिखें और एक question skip करें। Coding mode में C, C++, Java या Python चुनें। Editor submission को text की तरह भेजता है।
3. Result में practice score, हर criterion का score और revision roadmap देखें। PDF download करें।
4. Dashboard में score trend और topic performance खोलें। History से session दोबारा खोल सकते हैं या delete कर सकते हैं।
5. Resume studio में एक text-based, unlocked PDF upload करें। Saved skills के साथ नया personalized interview शुरू करें। Resume analysis उसी screen से delete किया जा सकता है।

### OpenAI चालू करें

`.env` में `OPENAI_API_KEY` और वैकल्पिक रूप से `OPENAI_MODEL` सेट करें। Default model `gpt-4o-mini` है। Server restart करें। Interview setup और resume upload के consent checkboxes को अलग-अलग चुनना पड़ता है। Interview में opt-in settings, entered answers और चुने गए resume skills पर लागू होता है। Resume analysis का opt-in extracted PDF text पर लागू होता है। API request server से जाती है और Responses API में `store: false` सेट होता है। Failed requests और invalid JSON पर UI में **Demo fallback** label दिखता है। Key version control में commit न करें।

Demo evaluation terminology और answer detail पर आधारित heuristic है। Coding demo model answers optimized approaches और complexity समझाते हैं। Live AI static review language-specific sample code दे सकता है। दोनों modes approximate practice feedback देते हैं और server arbitrary code execute नहीं करता।

### Voice और charts

Chrome या Edge में localhost अथवा HTTPS पर microphone controls आज़माएँ। Browser support या permission के बिना text answer इस्तेमाल करें। Browser का speech service audio process कर सकता है। Mic recording InterviewAI database में save नहीं होती। Coding answers text editor में दिए जाते हैं। Question playback उपलब्ध होने पर coding page पर भी चलता है।

Dashboard Chart.js को pinned CDN URL से load करता है। CDN न मिलने पर स्थानीय Canvas charts और expandable score data काम करते हैं।

## Project structure

```text
InterviewAI/
  app.py             Flask routes, sessions, access control and PDF reports
  ai.py              OpenAI requests, structured validation and demo feedback
  catalog.py         Roles and sample question banks
  db.py              SQLite connection and Flask-Login user model
  schema.sql         Database schema
  init_db.py         Database setup and optional demo-account seed
  templates/         Jinja HTML pages
  static/            CSS, UI behavior, voice controls and dashboard charts
  tests/             Automated application tests
  docs/              Architecture, ER and data flow diagrams
  requirements.txt
  .env.example
  .gitignore
```

## Tests

```bash
python -m pytest -q
```

Tests use temporary SQLite databases. They cover authentication, CSRF, all four interview types, 5/10/15-question sessions, duplicate submissions, resume validation and deletion, access control, PDF export, demo question coverage, and mocked OpenAI success, consent, malformed output and rate limiting.

## Deployment

1. Create a Python 3.11 or 3.12 environment and install `requirements.txt`.
2. Generate a secret with `python -c "import secrets; print(secrets.token_hex(32))"`. Configure `SECRET_KEY` and `COOKIE_SECURE=1` as service environment variables. Configure the OpenAI key only if needed.
3. Use a single host with persistent storage. Mount a writable persistent volume at `instance/` so SQLite survives restarts. Run `python init_db.py` without `--sample`.
4. Start Waitress behind an HTTPS reverse proxy on the same host.

```bash
python -m pip install waitress==3.0.2
waitress-serve --listen=127.0.0.1:8000 --call app:create_app
```

5. Route TLS traffic to port 8000, restrict direct access to that port, configure login and request rate limits at the proxy, and allow sufficient upstream time for two sequential AI requests. Keep the same `SECRET_KEY` across restarts and back up SQLite using its backup API or while the service is stopped.

Public hosting and a live OpenAI request require the host and API credentials. This project omits password recovery, email verification, OCR for scanned PDFs, compiled code execution and multilingual PDF font embedding. The built-in PDF export font can replace characters outside its supported encoding. For diagrams, open [docs/diagrams.md](docs/diagrams.md).
