"use strict";

const assetSelect = document.getElementById("asset-select");
const horizonSelect = document.getElementById("horizon-select");
const refreshButton = document.getElementById("refresh-button");
const statusMessage = document.getElementById("status-message");
const uploadForm = document.getElementById("upload-form");
const fileInput = document.getElementById("csv-file");
const uploadButton = document.getElementById("upload-button");
const uploadTitle = document.getElementById("upload-title");
const chart = document.getElementById("forecast-chart");
const svgNamespace = "http://www.w3.org/2000/svg";
let selectedFile = null;

function setStatus(message, isError = false) {
  statusMessage.textContent = message;
  statusMessage.classList.toggle("visible", Boolean(message));
  statusMessage.classList.toggle("error", isError);
}

function number(value, decimals = 1) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return "—";
  return Number(value).toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

function setKpi(id, value, unit, decimals = 1) {
  const container = document.getElementById(id);
  container.replaceChildren(document.createTextNode(number(value, decimals)));
  const suffix = document.createElement("span");
  suffix.textContent = " " + unit;
  container.append(suffix);
}

function svgElement(tag, attributes = {}) {
  const node = document.createElementNS(svgNamespace, tag);
  Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, String(value)));
  return node;
}

function drawChart(data) {
  const history = data.history || [];
  const forecast = data.forecast || [];
  const values = history.map((p) => Number(p.generation_mw));
  forecast.forEach((p) => values.push(Number(p.lower_mw), Number(p.upper_mw)));
  const maximum = Math.max(1, ...values.filter(Number.isFinite)) * 1.12;
  const left = 62; const right = 980; const top = 24; const bottom = 318;
  const total = Math.max(2, history.length + forecast.length - 1);
  const x = (i) => left + ((right - left) * i) / total;
  const y = (v) => bottom - (Number(v) / maximum) * (bottom - top);
  chart.replaceChildren();
  const title = svgElement("title", { id: "chart-title" });
  title.textContent = "Observed and forecast renewable generation";
  const description = svgElement("desc", { id: "chart-description" });
  description.textContent = "Recent generation is shown in blue and forecast output is shown in green with an empirical error range.";
  chart.append(title, description);

  for (let tick = 0; tick <= 4; tick += 1) {
    const value = maximum * tick / 4;
    const yy = y(value);
    chart.append(svgElement("line", { x1: left, y1: yy, x2: right, y2: yy, class: "chart-grid-line" }));
    const label = svgElement("text", { x: left - 12, y: yy + 4, "text-anchor": "end", class: "chart-axis-label" });
    label.textContent = number(value, 0);
    chart.append(label);
  }

  const observed = history.map((point, i) => (i ? "L" : "M") + x(i) + "," + y(point.generation_mw)).join(" ");
  if (observed) chart.append(svgElement("path", { d: observed, class: "chart-observed-line" }));
  if (forecast.length && history.length) {
    const start = history.length - 1;
    const upper = forecast.map((point, i) => x(start + i + 1) + "," + y(point.upper_mw));
    const lower = forecast.map((point, i) => x(start + i + 1) + "," + y(point.lower_mw)).reverse();
    const anchor = x(start) + "," + y(history[history.length - 1].generation_mw);
    chart.append(svgElement("polygon", { points: [anchor].concat(upper, lower, [anchor]).join(" "), class: "chart-forecast-band" }));
    const predicted = [anchor].concat(forecast.map((point, i) => x(start + i + 1) + "," + y(point.generation_mw))).join(" ");
    chart.append(svgElement("polyline", { points: predicted, class: "chart-forecast-line" }));
  }
  [[left, "−72h", "start"], [x(Math.max(0, history.length - 1)), "NOW", "middle"], [right, "+" + forecast.length + "h", "end"]].forEach(([xPos, value, align]) => {
    const label = svgElement("text", { x: xPos, y: 345, "text-anchor": align, class: "chart-axis-label" });
    label.textContent = value;
    chart.append(label);
  });
  document.getElementById("chart-range").textContent = "Next " + forecast.length + " hours · MW";
}

function renderTable(forecast) {
  const body = document.getElementById("forecast-table-body");
  body.replaceChildren();
  forecast.slice(0, 48).forEach((point) => {
    const row = document.createElement("tr");
    const time = new Date(point.timestamp).toLocaleString([], { month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "UTC", timeZoneName: "short" });
    [time, number(point.generation_mw, 2), number(point.lower_mw, 2), number(point.upper_mw, 2)].forEach((value) => {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    });
    body.append(row);
  });
  if (forecast.length > 48) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 4;
    cell.className = "table-empty";
    cell.textContent = "Showing the first 48 of " + forecast.length + " forecast hours.";
    row.append(cell);
    body.append(row);
  }
}

function render(data) {
  const forecast = data.forecast || [];
  const average = forecast.length ? forecast.reduce((sum, point) => sum + Number(point.generation_mw), 0) / forecast.length : null;
  setKpi("kpi-average", average, "MW", 1);
  setKpi("kpi-rmse", data.metrics && data.metrics.rmse_mw, "MW", 2);
  setKpi("kpi-mae", data.metrics && data.metrics.mae_mw, "MW", 2);
  setKpi("kpi-samples", data.validation && data.validation.samples, "hours", 0);
  document.getElementById("model-name").textContent = data.model || "Forecast model";
  document.getElementById("baseline-rmse").textContent = number(data.baseline_metrics && data.baseline_metrics.rmse_mw, 2) + " MW";
  document.getElementById("updated-at").textContent = "Updated " + new Date(data.generated_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  drawChart(data);
  renderTable(forecast);
}

async function requestForecast(url, options = {}) {
  refreshButton.disabled = true;
  uploadButton.disabled = true;
  setStatus("Evaluating the time series and generating the forecast…");
  try {
    const response = await fetch(url, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(payload.detail || "Request failed (" + response.status + ").");
    render(payload);
    setStatus("Forecast updated. Model metrics use a chronological holdout; the range is empirical.");
  } catch (error) {
    setStatus(error.message || "Unable to generate the forecast.", true);
  } finally {
    refreshButton.disabled = false;
    uploadButton.disabled = !selectedFile;
  }
}

function loadDemo() {
  const params = new URLSearchParams({ asset: assetSelect.value, horizon: horizonSelect.value });
  requestForecast("/api/v1/demo?" + params.toString());
}

refreshButton.addEventListener("click", loadDemo);
assetSelect.addEventListener("change", loadDemo);
horizonSelect.addEventListener("change", loadDemo);
fileInput.addEventListener("change", () => {
  selectedFile = fileInput.files && fileInput.files[0] ? fileInput.files[0] : null;
  uploadTitle.textContent = selectedFile ? selectedFile.name : "Choose a CSV file or drop it here";
  uploadButton.disabled = !selectedFile;
});

uploadForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!selectedFile) return;
  if (!selectedFile.name.toLowerCase().endsWith(".csv")) {
    setStatus("Select a file with a .csv extension.", true);
    return;
  }
  const formData = new FormData();
  formData.append("file", selectedFile);
  requestForecast("/api/v1/forecast?horizon=" + encodeURIComponent(horizonSelect.value), { method: "POST", body: formData });
});

const dropZone = document.querySelector(".upload-zone");
["dragenter", "dragover"].forEach((name) => dropZone.addEventListener(name, (event) => {
  event.preventDefault();
  dropZone.classList.add("drag-active");
}));
["dragleave", "drop"].forEach((name) => dropZone.addEventListener(name, (event) => {
  event.preventDefault();
  dropZone.classList.remove("drag-active");
}));
dropZone.addEventListener("drop", (event) => {
  const file = event.dataTransfer && event.dataTransfer.files ? event.dataTransfer.files[0] : null;
  if (!file) return;
  selectedFile = file;
  uploadTitle.textContent = file.name;
  uploadButton.disabled = false;
});

loadDemo();
