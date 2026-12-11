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
  form.addEventListener("submit", event => {
    if (pending) {
      event.preventDefault();
      return;
    }
    pending = true;
    status.textContent = form.dataset.loading;
    form.setAttribute("aria-busy", "true");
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
