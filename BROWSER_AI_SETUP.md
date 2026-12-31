# InterviewAI: free browser inference (experimental)

This patch is based on the existing InterviewAI code and its Neon PostgreSQL update.
It does not change the database schema, personal accounts, or history.

## Upload to GitHub

Extract the ZIP. Upload app.py, ai.py and BROWSER_AI_SETUP.md to the repository
root (main). Upload the changed contents of static/, templates/, and tests/ to
their corresponding existing directories. Do not upload the ZIP itself and do
not replace entire directories with this partial update. Commit the changes and
wait for the production Vercel deployment to become Ready.

## Test

1. Open your live website in an updated WebGPU-compatible browser.
2. Create a new practice interview. Select **Use free Browser AI (experimental,
   no API key)**. Leave the optional OpenAI consent unchecked.
3. Press Begin interview. The first model load may take several minutes and
   will download public model files. The browser may cache them.
4. Look for the **Browser AI** label beside the question. Submit a short sample
   answer and complete the interview to inspect the feedback and result.
5. If you see **Demo fallback**, WebGPU, model loading or structured output failed.
   You may use the Continue in Demo mode button, or retry on a compatible device.

The browser mode does not call the paid OpenAI API. The existing separate paid
mode remains optional. Remove the OPENAI_API_KEY Vercel variable if you never
intend to use it. Browser model processing occurs on-device; answers and feedback
are still submitted to and stored by the existing authenticated backend.
Do not put API keys or contact details in interview answers.

Model: SmolLM2-360M-Instruct-q4f32_1-MLC, via version-pinned WebLLM 0.2.82.
The model is very small and may give inaccurate, repetitive, or invalid answers;
all browser-generated scores are unverified, educational practice estimates.
The backend checks structured JSON and falls back to demo scoring if necessary.
Browser AI can generate questions and feedback; the existing roadmap is
rule-based using the saved scores. Resume extraction stays on its existing path;
saved resume skills can tailor the initial browser question. Answers longer
than 1,800 characters use demo feedback rather than exceed model context.
Weights and the runtime load from public CDNs; internet access and compatible
WebGPU drivers are required. Do not force-enable GPU flags if unsupported.
If the laptop becomes unstable, stop the test and use Demo mode.

## Verification

Python and JS syntax checked. Backend tests used SQLite and synthetic browser
payloads; no actual WebGPU inference or live Vercel/Neon deployment was tested.
