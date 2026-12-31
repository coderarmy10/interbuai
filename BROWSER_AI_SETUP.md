# InterviewAI — free Hybrid AI (v4)

This update retains the existing Flask/Neon application and database schema.
It replaces the fragile requirement for fully structured model responses with a
hybrid practice flow: the first question comes from the existing question bank;
on-device AI attempts short natural-language coaching after each submitted answer.
An occasional related follow-up is used only when the model supplies a separate,
usable sample answer and the question is not an exact repeat. Otherwise the
question bank is used. Skipped questions do not run the model.

## Upload

Extract the ZIP. Upload the changed files to their matching existing GitHub
folders, not the ZIP and not a new nested project folder. Commit each group:

- Repository root: app.py, ai.py, BROWSER_AI_SETUP.md
- static/: app.js, browser-ai.js, browser-ai-worker.js
- templates/: base.html, setup.html, interview.html, result.html
- tests/: test_app.py, test_hybrid_worker.mjs (recommended for development)

Wait for Vercel's latest deployment to become Ready. Reload the site; the script
URLs are versioned for this update. Keep existing database settings and history.

## Verify

1. Start a new practice interview, select **Use free Hybrid AI**, and leave
   OpenAI consent unchecked. The first page should say **Question bank**.
2. Submit a short fictional/non-personal answer. This is when the model loads
   (the first use may download public model files) and generates local coaching.
3. On the next question, look at **Previous answer**:
   - AI coaching + AI score — usable text and five valid model score values.
   - AI coaching + demo score — usable AI-generated text, rule-based score.
   - Demo fallback — no usable local AI feedback; existing demo rubric.
   - Skipped — no AI inference was run for that answer.
4. At the end, expand Question feedback to read any Browser AI coaching,
   source labels and reference sample answer. The PDF includes saved coaching.

## Limitations and privacy

Model: SmolLM2-360M-Instruct-q4f32_1-MLC, WebLLM 0.2.82. The model is small and
its output and scores are unverified. Numeric validation checks the range
and format, not correctness. The rule-based rubric checks length and keyword
overlap, not hiring suitability. The preparation roadmap is rule-based.
The reference sample is sent to the browser for local inference as practice
material; the browser is not a secure exam environment.

No paid API call is made in Hybrid mode. Browser/model files require internet
access initially and WebGPU support. Your existing backend still saves answers
and coaching in authenticated private interview history. Do not include contact
details, credentials or other personal data. Longer answers (>1,800 characters)
skip model inference to avoid context limits. A user may continue with demo
feedback if generation is slow. If the device hangs or overheats, stop testing.
Do not disable browser or device security settings.

## Tests

Run python -m pytest -q and node tests/test_hybrid_worker.mjs.
The current backend suite passed with SQLite (13 tests) and 14 mocked browser
worker scenarios passed. No live laptop WebGPU or production Neon inference
was run within this test environment.
