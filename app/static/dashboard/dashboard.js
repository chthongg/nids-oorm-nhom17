const DEMO = { importBatchId: 2, predictionBatchId: 3 };
const state = {
  flows: { page: 1, pageSize: 50 },
  alerts: { page: 1, pageSize: 50 },
  charts: {},
};

const pages = [
  ["overview", "Overview", "/dashboard/index.html"],
  ["flows", "Flows", "/dashboard/flows.html"],
  ["alerts", "Alerts", "/dashboard/alerts.html"],
  ["imports", "Imports", "/dashboard/imports.html"],
  ["model", "Model/Experiment", "/dashboard/model.html"],
];

function initShell() {
  const shell = document.getElementById("dashboardShell");
  if (!shell) return;
  const current = document.body.dataset.page;
  shell.innerHTML = `
    <nav class="sb-topnav navbar navbar-expand navbar-dark bg-dark">
      <a class="navbar-brand ps-3" href="/dashboard/index.html">NIDS Baseline</a>
      <button class="btn btn-link btn-sm order-1 order-lg-0 me-4 me-lg-0" id="sidebarToggle" type="button">Menu</button>
      <span class="navbar-text ms-auto me-3">Import batch ${DEMO.importBatchId} / Prediction batch ${DEMO.predictionBatchId}</span>
    </nav>
    <div id="layoutSidenav">
      <div id="layoutSidenav_nav">
        <nav class="sb-sidenav accordion sb-sidenav-dark">
          <div class="sb-sidenav-menu">
            <div class="nav">
              <div class="sb-sidenav-menu-heading">Baseline Demo</div>
              ${pages.map(([key, label, href]) => `<a class="nav-link ${current === key ? "active" : ""}" href="${href}">${label}</a>`).join("")}
              <div class="sb-sidenav-menu-heading">Data Scope</div>
              <div class="px-3 small text-white-50">Static dashboard / API pagination / no auth/RLS</div>
            </div>
          </div>
        </nav>
      </div>
      <div id="layoutSidenav_content"><main class="container-fluid px-4" id="pageContent"></main></div>
    </div>`;
  document.getElementById("sidebarToggle")?.addEventListener("click", () => {
    document.body.classList.toggle("sb-sidenav-toggled");
  });
  const pageContent = document.getElementById("pageContent");
  const template = document.getElementById("pageTemplate");
  if (pageContent && template) pageContent.append(template.content.cloneNode(true));
}

function query(extra = {}) {
  return compactQuery({
    import_batch_id: numberParam("import_batch_id", DEMO.importBatchId),
    prediction_batch_id: numberParam("prediction_batch_id", DEMO.predictionBatchId),
    ...extra,
  });
}

function compactQuery(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== "" && value !== null && value !== undefined) search.set(key, value);
  });
  return search.toString();
}

function urlParams() {
  return new URLSearchParams(window.location.search);
}

function numberParam(name, fallback) {
  const value = urlParams().get(name);
  const parsed = Number(value);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

function applyInitialFilters() {
  const params = urlParams();
  [
    ["label", "labelFilter"],
    ["protocol", "protocolFilter"],
    ["q", "qFilter"],
    ["page_size", "pageSize"],
    ["severity", "severityFilter"],
    ["status", "statusFilter"],
    ["label", "predictedLabelFilter"],
  ].forEach(([param, id]) => {
    const element = document.getElementById(id);
    const value = params.get(param);
    if (element && value !== null) element.value = value;
  });
}

async function api(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  return response.json();
}

function setStatus(message = "", kind = "muted") {
  const el = document.getElementById("pageStatus");
  if (!el) return;
  el.className = `small mt-2 text-${kind}`;
  el.textContent = message;
}

async function withStatus(work, loading = "Loading...") {
  try {
    setStatus(loading, "muted");
    await work();
    setStatus("");
  } catch (error) {
    console.error(error);
    setStatus(`Error: ${error.message}`, "danger");
  }
}

function text(id, value) {
  const element = document.getElementById(id);
  if (element) element.textContent = value ?? "";
}

function fmt(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "number") return value.toLocaleString();
  return String(value);
}

function fmtNumber(value, digits = 0) {
  if (value === null || value === undefined || value === "") return "";
  return Number(value).toLocaleString(undefined, { maximumFractionDigits: digits });
}

function esc(value) {
  return fmt(value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[ch]);
}

function badge(value) {
  const label = esc(value);
  const key = label.toLowerCase().replace(/[^a-z]+/g, "-");
  return `<span class="badge severity-${key}">${label}</span>`;
}

function rows(targetId, items, columns) {
  const target = document.getElementById(targetId);
  if (!target) return;
  target.innerHTML = items.length
    ? items.map((item) => `<tr>${columns.map((column) => `<td class="${column.className || ""}">${column.render ? column.render(item) : esc(item[column.key])}</td>`).join("")}</tr>`).join("")
    : `<tr><td colspan="${columns.length}" class="text-muted">No rows</td></tr>`;
}

function setPager(prefix, data, stateKey, loadFn) {
  text(`${prefix}Page`, `${data.page} / ${data.pages || 1}`);
  text(`${prefix}Total`, fmt(data.total));
  const prev = document.getElementById(`${prefix}Prev`);
  const next = document.getElementById(`${prefix}Next`);
  if (prev) {
    prev.disabled = data.page <= 1;
    prev.onclick = () => {
      state[stateKey].page -= 1;
      loadFn();
    };
  }
  if (next) {
    next.disabled = data.page >= data.pages;
    next.onclick = () => {
      state[stateKey].page += 1;
      loadFn();
    };
  }
}

function chart(id, type, labels, values, colors) {
  const canvas = document.getElementById(id);
  if (!canvas || !window.Chart) return;
  state.charts[id]?.destroy();
  state.charts[id] = new Chart(canvas, {
    type,
    data: { labels, datasets: [{ data: values, backgroundColor: colors }] },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: type === "bar" ? "top" : "bottom" } },
      scales: type === "bar" ? { y: { beginAtZero: true } } : {},
    },
  });
}

function colors(count) {
  return ["#0d6efd", "#dc3545", "#ffc107", "#d63384", "#6f42c1", "#198754", "#20c997"].slice(0, count);
}

async function populateFilterOptions() {
  const labels = await api("/api/labels");
  const labelOptions = labels.items.map((item) => `<option>${esc(item.label_name)}</option>`).join("");
  document.querySelectorAll("[data-label-options]").forEach((el) => {
    el.insertAdjacentHTML("beforeend", labelOptions);
  });
}

async function loadOverview() {
  await withStatus(async () => {
    const [overview, model, experiment, preview] = await Promise.all([
      api(`/api/overview?${query()}`),
      api("/api/model-info"),
      api(`/api/experiment-summary?${query()}`),
      api(`/api/flows?import_batch_id=${DEMO.importBatchId}&page_size=10&sort=latest`),
    ]);
    text("flowsCount", fmt(overview.counts.flows));
    text("openAlertsCount", fmt(overview.counts.open_alerts));
    text("openCriticalAlertsCount", fmt(overview.counts.open_critical_alerts));
    text("activeModel", model.active_model?.model_name || "");
    text("experimentCaveat", experiment.caveats.join(" "));
    chart("severityChart", "doughnut", overview.alerts_by_severity.map((x) => x.severity), overview.alerts_by_severity.map((x) => x.count), ["#dc3545", "#d63384", "#ffc107"]);
    rows("overviewFlowRows", preview.items, [
      { key: "flow_id", render: (item) => fmt(item.flow_id) },
      { key: "flow_timestamp", render: (item) => esc(item.flow_timestamp).replace("T", " ").slice(0, 19) },
      { key: "source_ip", render: (item) => `${esc(item.source_ip)}:${esc(item.source_port)}` },
      { key: "destination_ip", render: (item) => `${esc(item.destination_ip)}:${esc(item.destination_port)}` },
      { key: "protocol" },
      { key: "raw_label", render: (item) => badge(item.raw_label) },
      { key: "predicted_label", render: (item) => badge(item.predicted_label) },
    ]);
  });
}

async function loadFlows() {
  await withStatus(async () => {
    const label = document.getElementById("labelFilter")?.value || "";
    const protocol = document.getElementById("protocolFilter")?.value || "";
    const q = document.getElementById("qFilter")?.value || "";
    const pageSize = document.getElementById("pageSize")?.value || state.flows.pageSize;
    const importBatchId = numberParam("import_batch_id", DEMO.importBatchId);
    state.flows.pageSize = Number(pageSize);
    const data = await api(`/api/flows?${compactQuery({
      import_batch_id: importBatchId,
      page: state.flows.page,
      page_size: state.flows.pageSize,
      label,
      protocol,
      q,
    })}`);
    rows("flowRows", data.items, [
      { key: "flow_id", render: (item) => fmt(item.flow_id) },
      { key: "flow_timestamp", render: (item) => esc(item.flow_timestamp).replace("T", " ").slice(0, 19) },
      { key: "source_ip", render: (item) => `${esc(item.source_ip)}:${esc(item.source_port)}` },
      { key: "destination_ip", render: (item) => `${esc(item.destination_ip)}:${esc(item.destination_port)}` },
      { key: "protocol" },
      { key: "flow_duration", render: (item) => fmtNumber(item.flow_duration) },
      { key: "total_fwd_packets", render: (item) => fmtNumber(item.total_fwd_packets) },
      { key: "total_backward_packets", render: (item) => fmtNumber(item.total_backward_packets) },
      { key: "total_length_fwd_packets", render: (item) => fmtNumber(item.total_length_fwd_packets) },
      { key: "total_length_bwd_packets", render: (item) => fmtNumber(item.total_length_bwd_packets) },
      { key: "raw_label", render: (item) => badge(item.raw_label) },
      { key: "predicted_label", render: (item) => badge(item.predicted_label) },
    ]);
    setPager("flow", data, "flows", loadFlows);
  });
}

async function loadAlerts() {
  await withStatus(async () => {
    const severity = document.getElementById("severityFilter")?.value || "";
    const status = document.getElementById("statusFilter")?.value || "";
    const label = document.getElementById("predictedLabelFilter")?.value || "";
    const data = await api(`/api/alerts?${query({ page: state.alerts.page, page_size: state.alerts.pageSize, severity, status, label })}`);
    rows("alertRows", data.items, [
      { key: "severity", render: (item) => badge(item.severity) },
      { key: "alert_type" },
      { key: "source_ip", render: (item) => `${esc(item.source_ip)} to ${esc(item.destination_ip)}:${esc(item.destination_port)}` },
      { key: "predicted_label", render: (item) => badge(item.predicted_label) },
      { key: "status", render: (item) => badge(item.status) },
      { key: "created_at", render: (item) => esc(item.created_at).replace("T", " ").slice(0, 19) },
    ]);
    setPager("alert", data, "alerts", loadAlerts);
  });
}

async function loadImports() {
  await withStatus(async () => {
    const data = await api("/api/import-batches");
    rows("importRows", data.items, [
      { key: "batch_id", render: (item) => item.batch_id === 2 ? `<strong>${item.batch_id} demo</strong>` : esc(item.batch_id) },
      { key: "source_type" },
      { key: "status", render: (item) => badge(item.status) },
      { key: "total_rows", render: (item) => fmt(item.total_rows) },
      { key: "imported_rows", render: (item) => fmt(item.imported_rows) },
      { key: "failed_rows", render: (item) => fmt(item.failed_rows) },
      { key: "diagnostics_summary", className: "truncate" },
    ]);
  });
}

async function loadModel() {
  await withStatus(async () => {
    const [model, dist, experiment] = await Promise.all([
      api("/api/model-info"),
      api(`/api/predictions/distribution?${query()}`),
      api(`/api/experiment-summary?${query()}`),
    ]);
    text("modelName", model.active_model?.model_name);
    text("modelAlgorithm", model.active_model?.algorithm);
    text("featureCount", model.active_model?.expected_feature_count);
    text("artifactPaths", [
      model.active_model?.artifact_path,
      model.active_model?.scaler_path,
      model.active_model?.label_encoder_path,
      model.active_model?.feature_names_path,
    ].filter(Boolean).join(" / "));
    const batch3 = model.prediction_batches.find((item) => item.prediction_batch_id === DEMO.predictionBatchId);
    text("predictionBatchSummary", batch3 ? `Batch ${batch3.prediction_batch_id}: ${fmt(batch3.predicted_flows)} predicted, ${fmt(batch3.failed_flows)} failed` : "");
    text("modelCaveats", experiment.caveats.join(" "));
    rows("truePredRows", dist.true_vs_predicted, [
      { key: "true_label", render: (item) => badge(item.true_label) },
      { key: "predicted_label", render: (item) => badge(item.predicted_label) },
      { key: "count", render: (item) => fmt(item.count) },
    ]);
    rows("metricRows", [
      { metric: "Import time", evidence: "33.428s for stratified batch 2" },
      { metric: "Prediction time", evidence: "16.663s for prediction batch 3" },
      { metric: "Next", evidence: "Query latency, EXPLAIN ANALYZE, connection pool, transaction/security evidence" },
    ], [{ key: "metric" }, { key: "evidence" }]);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initShell();
  const page = document.body.dataset.page;
  const loaders = { overview: loadOverview, flows: loadFlows, alerts: loadAlerts, imports: loadImports, model: loadModel };
  if (page === "flows" || page === "alerts") {
    populateFilterOptions()
      .catch(console.error)
      .finally(() => {
        applyInitialFilters();
        loaders[page]?.();
      });
  } else {
    loaders[page]?.();
  }
  document.querySelectorAll("[data-refresh]").forEach((button) => {
    button.addEventListener("click", () => {
      if (button.dataset.resetPage === "flows") state.flows.page = 1;
      if (button.dataset.resetPage === "alerts") state.alerts.page = 1;
      loaders[button.dataset.refresh]?.();
    });
  });
});
