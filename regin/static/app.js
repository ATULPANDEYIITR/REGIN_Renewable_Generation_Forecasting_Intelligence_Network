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
const profileChart = document.getElementById("hourly-profile-chart");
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

function drawProfileChart(profile) {
  const values = profile || [];
  profileChart.replaceChildren();
  const title = svgElement("title", { id: "profile-chart-title" });
  title.textContent = "Average generation by UTC hour";
  const description = svgElement("desc", { id: "profile-chart-description" });
  description.textContent = "Mean generation in megawatts for each hour from 00 through 23 UTC.";
  profileChart.append(title, description);
  const maximum = Math.max(1, ...values.map((point) => Number(point.mean_mw)).filter(Number.isFinite));
  const left = 16; const right = 704; const top = 12; const bottom = 103;
  for (let tick = 0; tick <= 2; tick += 1) {
    const y = bottom - ((bottom - top) * tick) / 2;
    profileChart.append(svgElement("line", { x1: left, y1: y, x2: right, y2: y, class: "profile-grid-line" }));
  }
  values.forEach((point) => {
    const hour = Number(point.hour);
    const value = Number(point.mean_mw);
    if (!Number.isInteger(hour) || hour < 0 || hour > 23 || !Number.isFinite(value)) return;
    const barHeight = Math.max(0, (value / maximum) * (bottom - top));
    const x = left + hour * ((right - left) / 24) + 4;
    profileChart.append(svgElement("rect", {
      x, y: bottom - barHeight, width: 18, height: barHeight,
      rx: 3, class: "profile-bar", "aria-label": hour + " UTC: " + number(value, 2) + " MW"
    }));
    if (hour % 4 === 0) {
      const label = svgElement("text", {
        x: x + 9, y: 126, "text-anchor": "middle", class: "profile-axis-label"
      });
      label.textContent = String(hour).padStart(2, "0");
      profileChart.append(label);
    }
  });
}

function renderProfile(profile) {
  if (!profile) return;
  const generation = profile.generation || {};
  const energy = profile.energy || {};
  const ramps = profile.ramps || {};
  const quality = profile.quality || {};
  document.getElementById("profile-energy").textContent = number(energy.estimated_total_mwh, 1) + " MWh";
  document.getElementById("profile-average").textContent = number(generation.mean_mw, 2) + " MW";
  document.getElementById("profile-peak").textContent = number(generation.maximum_mw, 2) + " MW";
  document.getElementById("profile-ramp").textContent = number(ramps.p95_absolute_mw_per_hour, 2) + " MW/h";
  document.getElementById("profile-zero").textContent = number(quality.zero_output_percent, 1) + " %";
  document.getElementById("profile-count").textContent = number(profile.observations, 0);
  const start = profile.start_timestamp ? profile.start_timestamp.slice(0, 10) : "—";
  const end = profile.end_timestamp ? profile.end_timestamp.slice(0, 10) : "—";
  document.getElementById("profile-window").textContent = start + " to " + end + " · " + number(profile.coverage_hours, 0) + " consecutive UTC hours";
  drawProfileChart(profile.mean_generation_by_utc_hour);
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
  const skill = data.model_skill && data.model_skill.rmse_improvement_percent;
  document.getElementById("model-skill").textContent = skill === null || skill === undefined ? "Not defined" : number(skill, 1) + " %";
  const coverage = data.validation && data.validation.observed_interval_coverage_percent;
  document.getElementById("interval-coverage").textContent = coverage === null || coverage === undefined ? "Not available" : number(coverage, 1) + " %";
  document.getElementById("updated-at").textContent = "Updated " + new Date(data.generated_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  renderProfile(data.data_profile);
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
    setStatus("Forecast updated. Metrics use a chronological holdout; the error range is empirical.");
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
