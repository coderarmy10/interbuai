"use strict";

const root = document.documentElement;
const themeButtons = document.querySelectorAll(".theme");
let theme = localStorage.getItem("interviewai-theme") || "dark";

function setTheme(next) {
  theme = next;
  root.dataset.theme = theme;
  themeButtons.forEach(button => {
    button.textContent = theme === "dark" ? "☼" : "☾";
    button.setAttribute("aria-label", theme === "dark" ? "Switch to light mode" : "Switch to dark mode");
  });
  document.dispatchEvent(new Event("interviewai-theme"));
}

setTheme(theme);
themeButtons.forEach(button => button.addEventListener("click", () => {
  setTheme(theme === "dark" ? "light" : "dark");
  localStorage.setItem("interviewai-theme", theme);
}));

document.querySelectorAll("form[data-confirm]").forEach(form => {
  form.addEventListener("submit", event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});

document.querySelectorAll("form[data-loading]").forEach(form => {
  let pending = false;
  const status = form.querySelector(".loading");
  form.addEventListener("submit", async event => {
    if (pending) {
      event.preventDefault();
      return;
    }
    pending = true;
    status.textContent = form.dataset.loading;
    form.setAttribute("aria-busy", "true");
    const mode = form.dataset.browserMode;
    const useBrowser = mode === "interview" && event.submitter?.value !== "skip";
    if (useBrowser) {
      event.preventDefault();
      const submitter = event.submitter;
      form.querySelectorAll('input[type="hidden"][name="browser_feedback"]').forEach(input=>input.remove());
      const controls = Array.from(form.querySelectorAll("button[type=submit], button:not([type])"));
      // Keep answer/settings consistent with the generated feedback while the model is running.
      const editable = Array.from(form.querySelectorAll("select,textarea,input[type=checkbox]"));
      const savedStates = editable.map(element => [element,element.disabled]);
      // prepare reads form data synchronously after module import; disable editable fields only once it has read them.
      let task, importTimeout;
      const deadline=Date.now()+10000;
      controls.forEach(button => button.disabled = true);
      // Include the JavaScript module load in the same 10 second budget.
      // A stalled import falls back to the normal form POST.
      try {
        const module = await Promise.race([
          import("./browser-ai.js?v=5.1"),
          new Promise((_, reject)=>{importTimeout=setTimeout(()=>reject(new Error("Coaching load timeout")),10000);})
        ]);
        clearTimeout(importTimeout);
        task = module.prepareBrowserAI(form, submitter, status, deadline);
        savedStates.forEach(([element]) => element.disabled = true);
        controls.forEach(button => button.disabled = true);
        await task;
      } catch {
        // Fall back to the original, server-side practice session.
      } finally {
        clearTimeout(importTimeout);
        savedStates.forEach(([element,disabled]) => element.disabled = disabled);
        controls.forEach(button => button.disabled = false);
      }
      if (submitter?.name) {
        const field = document.createElement("input");
        field.type = "hidden";
        field.name = submitter.name;
        field.value = submitter.value;
        form.appendChild(field);
      }
      HTMLFormElement.prototype.submit.call(form);
    }
  });
  window.addEventListener("pageshow", () => {
    pending = false;
    status.textContent = "";
    form.removeAttribute("aria-busy");
  });
});

const timer = document.querySelector("#timer");
if (timer) {
  const start = Number(timer.dataset.start);
  const tick = () => {
    const seconds = Math.max(0, Math.floor(Date.now() / 1000 - start));
    timer.textContent = [Math.floor(seconds / 60), seconds % 60].map(n => String(n).padStart(2, "0")).join(":");
  };
  tick();
  setInterval(tick, 1000);
}

const speechControls = document.querySelector("#speech-controls");
if (speechControls && "speechSynthesis" in window) {
  speechControls.hidden = false;
  const read = document.querySelector("#read");
  const mute = document.querySelector("#mute");
  read.addEventListener("click", () => {
    speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(document.querySelector("#question-text").textContent.trim());
    utterance.lang = "en-IN";
    speechSynthesis.speak(utterance);
  });
  mute.addEventListener("click", () => {
    speechSynthesis.cancel();
    read.disabled = !read.disabled;
    mute.setAttribute("aria-pressed", String(read.disabled));
    mute.textContent = read.disabled ? "Unmute playback" : "Mute playback";
  });
  window.addEventListener("pagehide", () => speechSynthesis.cancel());
}

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const micControls = document.querySelector("#mic-controls");
if (micControls && Recognition) {
  micControls.hidden = false;
  const start = document.querySelector("#mic-start");
  const stop = document.querySelector("#mic-stop");
  const status = document.querySelector("#mic-status");
  const body = document.querySelector("#body");
  const recognition = new Recognition();
  recognition.lang = "en-IN";
  recognition.continuous = true;
  recognition.interimResults = false;
  recognition.onstart = () => {
    start.disabled = true;
    stop.disabled = false;
    status.textContent = "Listening…";
  };
  recognition.onend = () => {
    start.disabled = false;
    stop.disabled = true;
    if (status.textContent === "Listening…") status.textContent = "Microphone stopped.";
  };
  recognition.onerror = event => {
    status.textContent = `Microphone unavailable (${event.error}). You can type your answer.`;
  };
  recognition.onresult = event => {
    for (let index = event.resultIndex; index < event.results.length; index++) {
      const result = event.results[index];
      if (result.isFinal) body.value = `${body.value} ${result[0].transcript}`.trim().slice(0, body.maxLength);
    }
  };
  start.addEventListener("click", () => {
    try {
      if ("speechSynthesis" in window) speechSynthesis.cancel();
      recognition.start();
    } catch {
      status.textContent = "Could not start the microphone. You can type your answer.";
    }
  });
  stop.addEventListener("click", () => recognition.stop());
  window.addEventListener("pagehide", () => recognition.abort());
}
