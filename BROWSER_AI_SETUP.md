# InterviewAI — Hybrid AI V5

This is an update for the existing Flask/Neon/Vercel project; no database
migration or new environment variable is needed. Old saved interview scores
and feedback are not recalculated.

## Upload in this order

Extract the ZIP first. Upload files to the matching existing GitHub folders,
not the ZIP and not a new nested project folder. Commit each group:

1. Repository root: ai.py, app.py, rubric.py (new), BROWSER_AI_SETUP.md.
2. static/: app.js, browser-ai.js, browser-ai-worker.js.
3. templates/: base.html, setup.html, interview.html, result.html.
4. tests/: test_app.py, test_rubric.py, test_hybrid_worker.mjs (recommended).

Wait until the final Vercel deployment shows Ready. Do not delete or change
Neon or its existing environment variables. Refresh the site.
Chrome users may try Ctrl+Shift+R if a normal reload shows stale scripts.

## Verify a new session

- New interview: pick Software Developer, Fresher, Medium, Technical, 5 questions.
- Select Use free Hybrid AI and leave OpenAI consent unchecked.
- Start a new interview. Questions come from the authored question bank,
  with existing deterministic follow-ups where applicable.
- Submit a short fictional/non-personal practice answer.
- The next page shows one of:
  - AI coaching + rubric score: accepted, unverified local model coaching plus
    concept-based scoring.
  - Rubric feedback: model unavailable or coaching text did not pass checks.
  - Skipped: no answer and no local inference.
- Complete the interview and expand Question feedback. Check the concept
  indicators, missing concepts, practice scores and improved sample answers.
- Download the PDF; check that scoring source, details and samples are present.

V5 intentionally uses server-side concept scoring for all new Hybrid answers,
rather than allowing the small language model to invent a score or generate
question/sample pairs. The rubric uses authored concept aliases for 25
technical topics, coding topics, and general HR/behavioral answer-structure
indicators. It detects some obvious negations and caps simple keyword lists.
It cannot establish semantic correctness, assess all paraphrases, validate
code execution, or determine hiring suitability. For older/custom questions
without a matching rubric, the estimate is limited and uses reference terms.
Only new results use the rubric; prior V4 results retain their original labels.

Coaching is still produced by the free on-device model (SmolLM2 360M via WebLLM
0.2.82). The prompt is shorter. Outputs that are incomplete, generic,
unrelated by term matching, or not coaching-shaped are rejected; these
checks are not a factual accuracy guarantee. No partial output is kept on
timeouts. The user can immediately choose Continue with rubric feedback
if generation is slow. Long answers over 1800 characters skip inference.

WebGPU and internet for initial model-file downloads are required for local
coaching. No paid API call is made in Hybrid mode. Responses are saved to
authenticated interview history as before. Do not include personal details,
credentials or secrets. If the device hangs or overheats, stop model testing.

## Local verification

Run python -m pytest -q and node tests/test_hybrid_worker.mjs.
23 backend tests passed using SQLite, including five relevant paraphrased
technical answer checks, irrelevant answers, obvious negation, score limits,
feedback validation, full interviews, legacy V4 history and PDF generation.
15 mocked browser worker scenarios passed. Actual WebGPU performance,
live model quality and production Neon deployment are not tested here.
