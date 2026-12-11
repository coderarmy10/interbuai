"use strict";

const trend = document.querySelector("#progress-chart");
const topics = document.querySelector("#topic-chart");
let charts = [];

function drawCharts() {
  if (!window.Chart) {
    if (trend) drawOffline(trend, JSON.parse(trend.dataset.scores), 100, "line");
    if (topics) {
      const scores = JSON.parse(topics.dataset.scores);
      drawOffline(topics, JSON.parse(topics.dataset.topics).map(topic => scores[topic]), 10, "bar");
    }
    return;
  }
  charts.forEach(chart => chart.destroy());
  charts = [];
  const colors = getComputedStyle(document.documentElement);
  const color = colors.getPropertyValue("--muted").trim();
  const border = colors.getPropertyValue("--blue").trim();
  const grid = colors.getPropertyValue("--line").trim();
  const options = max => ({
    responsive: true, maintainAspectRatio: false,
    animation: !matchMedia("(prefers-reduced-motion: reduce)").matches,
    plugins: { legend: { display: false } },
    scales: { x: { ticks: { color }, grid: { color: grid } }, y: { min: 0, max, ticks: { color }, grid: { color: grid } } }
  });
  if (trend) {
    const data = JSON.parse(trend.dataset.scores);
    charts.push(new Chart(trend, {
      type: "line", data: { labels: data.map((_, index) => `#${index + 1}`),
        datasets: [{ data, borderColor: border, backgroundColor: border, tension: 0.22 }] }, options: options(100)
    }));
  }
  if (topics) {
    const labels = JSON.parse(topics.dataset.topics);
    const scores = JSON.parse(topics.dataset.scores);
    charts.push(new Chart(topics, {
      type: "bar", data: { labels, datasets: [{ data: labels.map(topic => scores[topic]),
        backgroundColor: border, borderRadius: 5 }] }, options: options(10)
    }));
  }
}
function drawOffline(canvas, data, max, kind) {
  const width = canvas.parentElement.clientWidth;
  const height = 205;
  const scale = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  const css = getComputedStyle(document.documentElement);
  const left = 32;
  const bottom = height - 22;
  const spacing = Math.max(1, (width - left - 14) / data.length);
  const y = value => bottom - value / max * (bottom - 12);
  for (let index = 0; index <= 4; index++) {
    const value = max * index / 4;
    ctx.fillStyle = css.getPropertyValue("--muted");
    ctx.fillText(String(value), 0, y(value) + 3);
    ctx.strokeStyle = css.getPropertyValue("--line");
    ctx.beginPath();
    ctx.moveTo(left, y(value));
    ctx.lineTo(width, y(value));
    ctx.stroke();
  }
  ctx.strokeStyle = css.getPropertyValue("--blue");
  ctx.fillStyle = css.getPropertyValue("--blue");
  ctx.lineWidth = 2;
  ctx.beginPath();
  data.forEach((value, index) => {
    const x = left + (index + 0.5) * spacing;
    if (kind === "bar") {
      const bar = Math.min(28, spacing * 0.55);
      ctx.fillRect(x - bar / 2, y(value), bar, bottom - y(value));
    } else if (index === 0) {
      ctx.moveTo(x, y(value));
    } else {
      ctx.lineTo(x, y(value));
    }
  });
  ctx.stroke();
  if (kind === "line") {
    data.forEach((value, index) => {
      ctx.beginPath();
      ctx.arc(left + (index + 0.5) * spacing, y(value), 3, 0, Math.PI * 2);
      ctx.fill();
    });
  }
}

drawCharts();
window.addEventListener("load", () => { if (window.Chart) drawCharts(); });
window.addEventListener("resize", () => { if (!window.Chart) drawCharts(); });
document.addEventListener("interviewai-theme", drawCharts);
