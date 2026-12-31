# InterviewAI — V5.1 fast answer checking

This patch applies on top of the deployed Hybrid AI V5. It removes the OpenAI
consent option from the interview setup page and disables that mode server-side
for new interviews, including older forms that submit consent=yes. An unfinished
interview previously configured for OpenAI now uses the quick practice rubric.
Saved answers, previous reports and stored consent history are unchanged.
Resume Studio's separate analysis setting is not changed by this patch.

## Upload

Extract the ZIP. Upload each group to its matching existing GitHub directory:

- Root: app.py, BROWSER_AI_SETUP.md.
- static/: app.js, browser-ai.js, browser-ai-worker.js.
- templates/: base.html, setup.html, interview.html.
- tests/: test_app.py, test_hybrid_worker.mjs, test_fast_coaching.mjs (new).

Keep the V5 ai.py, rubric.py, the existing tests/test_rubric.py, all other files,
database schema and environment variables. Wait for the latest Vercel deploy
to show Ready and refresh. Static URLs have a new version.

## Modes

Quick scoring (default, leave the optional Hybrid AI checkbox unchecked):
submits directly to Flask and uses the V5 concept-based rubric. No language
model wait. Actual network, database and server response times vary.

Optional Hybrid AI: attempts brief local coaching within a configured total
10-second browser-side wait budget including JavaScript loading, model setup
and generation. A complete accepted response can be saved with the same rubric
score. If that budget runs out, the worker is terminated and rubric feedback
is submitted instead. No partial text is saved. The worker has a shorter
48-token generation limit. The first model download or slow integrated GPU
may not finish inside this budget, so optional coaching can be less frequent.
Browser/device stalls and background tab throttling can affect timing; the
network/server time is additional. Use "Use quick feedback now" to cancel the
model wait immediately. No OpenAI calls are made by interview routes.

## Verify

1. Open New interview; confirm no Allow OpenAI checkbox is present.
2. Start a Technical practice interview with optional Hybrid AI unchecked.
   Submit a short non-personal practice answer; the next page should not wait
   for a model. Final results show concept-based scores.
3. Start another with optional Hybrid AI checked. Submit one answer and verify
   that coaching waits are bounded and the next question arrives with either
   Rubric feedback or AI coaching + rubric score.
4. Existing V5 result/PDF and saved history should remain available.

## Tests

25 backend tests passed on SQLite, including forged consent rejection and
completion of legacy unfinished OpenAI interviews with no external API call.
15 mocked model-worker tests and 11 fake-clock browser bridge scenarios passed
(for immediate bypass, valid reply, timeout, timeout including elapsed import
time, cancel, worker error, no output, and late result rejection).
Actual Vercel/Neon and WebGPU latency must still be verified by the user.
