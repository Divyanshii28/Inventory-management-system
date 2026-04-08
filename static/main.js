/* ============================================================
   BakeryIQ — main.js
   Pure vanilla JS SPA talking to a Flask backend via fetch()
   ============================================================ */
"use strict";

// ══════════════════════════════════════════════════════════════
// STATE
// ══════════════════════════════════════════════════════════════
const state = {
  user:      null,   // {name, role, avatar, pages}
  page:      null,   // active page key
  products:  [],     // [{Product ID, Product Name}]
  dataReady: false,
  chatKey:   localStorage.getItem("bakery_api_key") || "",
};

const ROLE_COLORS = { Admin: "#e74c3c", Manager: "#f39c12", Viewer: "#3498db" };

const CHART_COLORS = ["#4CAF50","#3498db","#e74c3c","#f39c12",
                      "#9b59b6","#1abc9c","#e67e22","#34495e"];

// Map page keys → HTML section IDs (avoids spaces/special chars in CSS selectors)
const PAGE_SLUGS = {
  "Executive Dashboard": "executive-dashboard",
  "AI Forecasting":      "ai-forecasting",
  "Smart Inventory":     "smart-inventory",
  "Expiry Risk (FEFO)": "expiry-risk",
  "Model Performance":   "model-performance",
  "AI Assistant":        "ai-assistant",
  "Export Reports":      "export-reports",
  "no-data":             "no-data",
};

const LAYOUT_BASE = {
  font: { family: "Inter, Segoe UI, sans-serif", size: 12 },
  margin: { l:40, r:20, t:50, b:40 },
  paper_bgcolor: "rgba(0,0,0,0)",
  plot_bgcolor:  "rgba(0,0,0,0)",
  template: "plotly_white",
  hoverlabel: { bgcolor:"white", font:{size:12} },
};

// ══════════════════════════════════════════════════════════════
// HELPERS
// ══════════════════════════════════════════════════════════════
const $ = (sel, ctx=document) => ctx.querySelector(sel);
const $$ = (sel, ctx=document) => [...ctx.querySelectorAll(sel)];
const fmt = n => new Intl.NumberFormat("en-IN").format(Math.round(n));
const fmtCur = n => "₹" + fmt(n);

function showSpinner(msg="Loading…") {
  $("#global-spinner").classList.remove("hidden");
  $("#spinner-text").textContent = msg;
}
function hideSpinner() { $("#global-spinner").classList.add("hidden"); }

function showAlert(el, msg, type="error") {
  el.className = `alert alert-${type}`;
  el.textContent = msg;
  el.classList.remove("hidden");
}
function hideAlert(el) { el.classList.add("hidden"); }

async function api(path, opts={}) {
  const res  = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    ...opts,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.error || `HTTP ${res.status}`);
  }
  return res.json();
}

function buildTable(container, rows, columns) {
  const html = `
    <table class="data-table">
      <thead><tr>${columns.map(c=>`<th>${c}</th>`).join("")}</tr></thead>
      <tbody>
        ${rows.map(r=>`<tr>${columns.map(c=>{
          const v = r[c];
          if (c === "Status") {
            const cls = v === "REORDER" ? "reorder" : v === "OVERSTOCK" ? "overstock" : "ok";
            return `<td><span class="badge badge-${cls}">${v}</span></td>`;
          }
          if (c === "Grade") {
            return `<td>${v}</td>`;
          }
          return `<td>${v ?? "–"}</td>`;
        }).join("")}</tr>`).join("")}
      </tbody>
    </table>`;
  container.innerHTML = html;
}

// ══════════════════════════════════════════════════════════════
// SCREENS
// ══════════════════════════════════════════════════════════════
function showScreen(id) {
  $$(".screen").forEach(s => s.classList.remove("active"));
  const s = $("#" + id);
  if (s) s.classList.add("active");
}

// ══════════════════════════════════════════════════════════════
// AUTH
// ══════════════════════════════════════════════════════════════
async function checkAuth() {
  try {
    const me = await api("/api/me");
    if (me.authenticated) {
      state.user = me;
      enterApp();
    } else {
      showScreen("login-screen");
    }
  } catch {
    showScreen("login-screen");
  }
}

async function doLogin() {
  const username = $("#inp-username").value.trim();
  const password = $("#inp-password").value;
  const errEl    = $("#login-error");

  if (!username || !password) { showAlert(errEl, "Please enter username and password."); return; }
  hideAlert(errEl);

  try {
    showSpinner("Signing in…");
    const res = await api("/api/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    state.user = res;
    hideSpinner();
    enterApp();
  } catch (e) {
    hideSpinner();
    showAlert(errEl, e.message || "Invalid credentials.");
  }
}

async function doLogout() {
  await api("/api/logout", { method: "POST" }).catch(() => {});
  state.user = null;
  state.dataReady = false;
  showScreen("login-screen");
}

// ══════════════════════════════════════════════════════════════
// ENTER APP
// ══════════════════════════════════════════════════════════════
async function enterApp() {
  showScreen("app-screen");
  renderUserBadge();
  renderNav();

  // Load API key from memory
  if (state.chatKey) $("#chat-api-key").value = state.chatKey;

  // Check data status
  showSpinner("Checking data…");
  try {
    const st = await api("/api/data/status");
    state.dataReady = st.loaded;
    if (state.dataReady) await loadProducts();
  } catch { state.dataReady = false; }
  hideSpinner();

  // Navigate to first page
  const firstPage = state.user.pages[0];
  if (state.dataReady) {
    navigateTo(firstPage);
  } else {
    showPage("no-data");
  }
}

function renderUserBadge() {
  const { name, role, avatar } = state.user;
  const color = ROLE_COLORS[role] || "#888";
  $("#user-badge").innerHTML = `
    <div class="badge-avatar" style="background:${color}">${avatar}</div>
    <div>
      <div class="badge-name">${name}</div>
      <div class="badge-role" style="background:${color}22;color:${color}">${role}</div>
    </div>`;
}

function renderNav() {
  const nav = $("#sidebar-nav");
  nav.innerHTML = "";
  const all = [
    ["📊 Executive Dashboard",  "Executive Dashboard"],
    ["🤖 AI Forecasting",       "AI Forecasting"],
    ["📦 Smart Inventory",      "Smart Inventory"],
    ["🗓️ Expiry Risk (FEFO)",   "Expiry Risk (FEFO)"],
    ["📑 Model Performance",    "Model Performance"],
    ["💬 AI Assistant",         "AI Assistant"],
    ["📤 Export Reports",       "Export Reports"],
  ];
  all.filter(([,k]) => state.user.pages.includes(k)).forEach(([label, key]) => {
    const btn = document.createElement("button");
    btn.className = "nav-item";
    btn.dataset.page = key;
    btn.innerHTML = `<span>${label}</span>`;
    btn.addEventListener("click", () => navigateTo(key));
    nav.appendChild(btn);
  });
}

async function loadProducts() {
  try {
    state.products = await api("/api/products");
    populateProductSelects();
  } catch { state.products = []; }
}

function populateProductSelects() {
  [$("#fc-product"), $("#fefo-product")].forEach(sel => {
    if (!sel) return;
    sel.innerHTML = state.products.map(p =>
      `<option value="${p["Product ID"]}">${p["Product Name"]}</option>`
    ).join("");
  });
}

// ══════════════════════════════════════════════════════════════
// NAVIGATION
// ══════════════════════════════════════════════════════════════
function showPage(key) {
  $$(".page").forEach(p => p.classList.add("hidden"));
  const slug = PAGE_SLUGS[key] || key;
  const pg = $(`#page-${slug}`);
  if (pg) pg.classList.remove("hidden");
  state.page = key;

  $$(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.page === key));
}

async function navigateTo(key) {
  if (!state.dataReady && key !== "no-data") {
    showPage("no-data");
    return;
  }
  showPage(key);
  switch (key) {
    case "Executive Dashboard": await loadDashboard(); break;
    case "Smart Inventory":     await loadInventory(); break;
    case "AI Assistant":        initChat();            break;
  }
}

// ══════════════════════════════════════════════════════════════
// UPLOAD
// ══════════════════════════════════════════════════════════════
async function doUpload() {
  const formData = new FormData();
  let hasAny = false;
  $$(".hidden-input").forEach(inp => {
    if (inp.files[0]) {
      formData.append(inp.dataset.key, inp.files[0]);
      hasAny = true;
    }
  });

  const statusEl = $("#upload-status");
  if (!hasAny) {
    statusEl.className = "upload-status alert alert-warning";
    statusEl.textContent = "Please select at least one CSV file.";
    statusEl.classList.remove("hidden");
    return;
  }

  showSpinner("Uploading & loading data…");
  try {
    await fetch("/api/data/upload", {
      method: "POST",
      credentials: "same-origin",
      body: formData,
    }).then(r => { if (!r.ok) throw new Error("Upload failed"); return r.json(); });

    state.dataReady = true;
    await loadProducts();
    hideSpinner();

    statusEl.className = "upload-status alert alert-success";
    statusEl.textContent = "✅ Data loaded successfully!";
    statusEl.classList.remove("hidden");
    setTimeout(() => statusEl.classList.add("hidden"), 3000);

    navigateTo("Executive Dashboard");
  } catch (e) {
    hideSpinner();
    statusEl.className = "upload-status alert alert-error";
    statusEl.textContent = "❌ " + (e.message || "Upload failed.");
    statusEl.classList.remove("hidden");
  }
}

// ══════════════════════════════════════════════════════════════
// EXECUTIVE DASHBOARD
// ══════════════════════════════════════════════════════════════
async function loadDashboard() {
  showSpinner("Loading dashboard…");
  try {
    const d = await api("/api/dashboard");
    hideSpinner();

    // Subtitle
    $("#dash-subtitle").textContent = `Live snapshot · Data through ${d.kpis.data_through}`;

    // KPIs
    const kpis = [
      { label:"Total Revenue",   value: fmtCur(d.kpis.total_revenue), sub:"All-time sales",       color:"#4CAF50", icon:"💰" },
      { label:"Total Orders",    value: fmt(d.kpis.total_orders),      sub:"Transactions",          color:"#3498db", icon:"🧾" },
      { label:"Avg Order Value", value: fmtCur(d.kpis.avg_order),      sub:"Per transaction",       color:"#9b59b6", icon:"📈" },
      { label:"Stockout Risks",  value: d.kpis.reorder_risk,           sub:"Items needing reorder", color:"#e74c3c", icon:"⚠️" },
      { label:"Inventory Value", value: fmtCur(d.kpis.stock_value),    sub:"Est. capital tied up",  color:"#f39c12", icon:"📦" },
    ];
    $("#kpi-row").innerHTML = kpis.map(k => `
      <div class="kpi-card" style="--card-color:${k.color}">
        <div class="kpi-icon">${k.icon}</div>
        <div class="kpi-label">${k.label}</div>
        <div class="kpi-value">${k.value}</div>
        <div class="kpi-sub" style="color:${k.color}">${k.sub}</div>
      </div>`).join("");

    // Reorder alert
    const alertEl = $("#dash-alert");
    if (d.reorder_alert && d.reorder_alert.length) {
      showAlert(alertEl, `⚠️ ${d.reorder_alert.length}+ products need reordering: ${d.reorder_alert.join(", ")}`, "warning");
    } else {
      hideAlert(alertEl);
    }

    // Revenue trend
    const t = d.revenue_trend;
    Plotly.newPlot("chart-revenue", [
      { x:t.dates, y:t.daily,   type:"bar",    name:"Daily Revenue", marker:{color:"#b8dfb8"}, opacity:0.7 },
      { x:t.dates, y:t.rolling, type:"scatter", name:"7-day avg",     line:{color:"#4CAF50",width:2.5} },
    ], { ...LAYOUT_BASE, title:"Daily Revenue with 7-day Trend", yaxis:{title:"Revenue (INR)"}, height:340 }, { responsive:true });

    // Category donut
    const cat = d.category_donut;
    Plotly.newPlot("chart-category", [{
      type:"pie", labels:cat.labels, values:cat.values, hole:0.55,
      marker:{colors:CHART_COLORS}, textinfo:"label+percent",
    }], { ...LAYOUT_BASE, title:"Revenue by Category", height:320, showlegend:false,
          annotations:[{text:"Revenue",x:0.5,y:0.5,font:{size:13},showarrow:false,font_color:"#666"}]
    }, { responsive:true });

    // Location bars
    const loc = d.location_bars;
    Plotly.newPlot("chart-location", [
      { x:loc.locations, y:loc.revenue, type:"bar",    name:"Revenue (INR)", marker:{color:"#4CAF50"}, yaxis:"y" },
      { x:loc.locations, y:loc.qty,     type:"scatter", name:"Units Sold",    mode:"lines+markers",
        marker:{size:8,color:"#3498db"}, line:{color:"#3498db",width:2}, yaxis:"y2" },
    ], { ...LAYOUT_BASE, title:"Performance by Store Location", height:320,
          yaxis:{title:"Revenue (INR)"}, yaxis2:{title:"Units Sold",overlaying:"y",side:"right"},
          legend:{orientation:"h",y:1.1} }, { responsive:true });

    // Top products
    const tp = d.top_products;
    Plotly.newPlot("chart-top-products", [{
      x: tp.revenue, y: tp.names, type:"bar", orientation:"h",
      marker:{color:tp.revenue, colorscale:[[0,"#c8e6c9"],[1,"#1b5e20"]]},
    }], { ...LAYOUT_BASE, title:"Top 10 Products by Revenue", xaxis:{title:"Revenue (INR)"}, height:380 }, { responsive:true });

    // Stock health
    const sh = d.stock_health;
    Plotly.newPlot("chart-stock-health", [{
      x:["Adequate","Reorder","Overstock"], y:[sh.Adequate,sh.Reorder,sh.Overstock],
      type:"bar", marker:{color:["#4CAF50","#e74c3c","#f39c12"]},
      text:[sh.Adequate,sh.Reorder,sh.Overstock], textposition:"outside",
    }], { ...LAYOUT_BASE, title:"Stock Health", height:300, yaxis:{title:"Products"} }, { responsive:true });

  } catch (e) {
    hideSpinner();
    alert("Dashboard error: " + e.message);
  }
}

// ══════════════════════════════════════════════════════════════
// AI FORECASTING
// ══════════════════════════════════════════════════════════════
async function runForecast() {
  const pid  = $("#fc-product").value;
  const days = parseInt($("#fc-days").value, 10);
  const fcEl = $("#fc-metrics");

  showSpinner("Training AI forecast model…");
  try {
    const d = await api("/api/forecast", {
      method: "POST",
      body: JSON.stringify({ product_id: pid, days }),
    });
    hideSpinner();

    $("#fc-placeholder").classList.add("hidden");
    $("#chart-forecast").classList.remove("hidden");
    $("#chart-importance").classList.remove("hidden");

    // Metrics
    fcEl.classList.remove("hidden");
    $("#fc-mae").textContent   = d.metrics.MAE;
    $("#fc-rmse").textContent  = d.metrics.RMSE;
    $("#fc-total").textContent = `${d.total_predicted} units`;

    // Forecast chart
    const upper = d.forecast.demand.map(v => v * 1.15);
    const lower = d.forecast.demand.map(v => Math.max(0, v * 0.85));
    const bandX = [...d.forecast.dates, ...[...d.forecast.dates].reverse()];
    const bandY = [...upper, ...[...lower].reverse()];

    Plotly.newPlot("chart-forecast", [
      { x:d.history.dates, y:d.history.qty, mode:"lines", name:"Historical",
        line:{color:"#3498db",width:2}, fill:"tozeroy", fillcolor:"rgba(52,152,219,0.08)" },
      { x:d.forecast.dates, y:d.forecast.demand, mode:"lines", name:"AI Forecast",
        line:{color:"#e74c3c",width:2.5,dash:"dot"} },
      { x:bandX, y:bandY, fill:"toself", fillcolor:"rgba(231,76,60,0.08)",
        line:{color:"rgba(0,0,0,0)"}, name:"Confidence band" },
    ], { ...LAYOUT_BASE, title:`Demand Forecast`, height:400, legend:{orientation:"h",y:1.1},
         xaxis:{title:"Date"}, yaxis:{title:"Units Sold"} }, { responsive:true });

    // Feature importance
    const features = ["Day of week","Is weekend","Month","Day of year","Lag 7d","Rolling mean 7d"];
    const fi = d.feature_importance;
    const fiPairs = features.map((f,i) => ({ f, v:fi[i] || 0 })).sort((a,b)=>a.v-b.v);
    Plotly.newPlot("chart-importance", [{
      x:fiPairs.map(p=>p.v), y:fiPairs.map(p=>p.f), type:"bar", orientation:"h",
      marker:{color:fiPairs.map(p=>p.v), colorscale:"Greens"},
    }], { ...LAYOUT_BASE, title:"What drives demand? (AI explainability)",
           height:280, coloraxis:{showscale:false} }, { responsive:true });

  } catch (e) {
    hideSpinner();
    alert("Forecast error: " + e.message);
  }
}

// ══════════════════════════════════════════════════════════════
// SMART INVENTORY
// ══════════════════════════════════════════════════════════════
let _invData = null;

async function loadInventory() {
  if (_invData) { renderInventory(_invData); return; }
  showSpinner("Calculating inventory plan…");
  try {
    const d = await api("/api/inventory");
    hideSpinner();
    _invData = d;
    renderInventory(d);
  } catch (e) {
    hideSpinner();
    alert("Inventory error: " + e.message);
  }
}

function renderInventory(d) {
  // Summary KPIs
  const { reorder, overstock, ok } = d.summary;
  $("#inv-summary").innerHTML = [
    { label:"Items to Reorder",  value:reorder,   color:"#e74c3c", icon:"🔴" },
    { label:"Overstocked Items", value:overstock,  color:"#f39c12", icon:"🟡" },
    { label:"Healthy Items",     value:ok,         color:"#4CAF50", icon:"🟢" },
  ].map(k=>`
    <div class="kpi-card" style="--card-color:${k.color}">
      <div class="kpi-icon">${k.icon}</div>
      <div class="kpi-label">${k.label}</div>
      <div class="kpi-value">${k.value}</div>
    </div>`).join("");

  // Replenishment table
  buildTable(
    $("#repl-table-wrap"),
    d.replenishment,
    ["Product","Category","Current Stock","Avg Daily Sales","Volatility (σ)","Safety Stock","Reorder Point","EOQ","Status"]
  );

  // ABC chart
  Plotly.newPlot("chart-abc", [
    { x:d.abc.products, y:d.abc.stock, type:"bar", name:"Stock Level",
      marker:{color:"#4CAF50"}, opacity:0.8, yaxis:"y" },
    { x:d.abc.products, y:d.abc.cumulative, mode:"lines+markers", name:"Cumulative %",
      line:{color:"#e74c3c",width:2}, marker:{size:5}, yaxis:"y2" },
  ], {
    ...LAYOUT_BASE,
    title:"ABC Inventory Analysis (Pareto)", height:420,
    yaxis:{title:"Stock Units"},
    yaxis2:{title:"Cumulative %",overlaying:"y",side:"right",range:[0,110]},
    legend:{orientation:"h",y:1.1},
    shapes:[{type:"line",y0:80,y1:80,x0:0,x1:1,xref:"paper",yref:"y2",
             line:{dash:"dash",color:"#f39c12",width:1.5}}],
  }, { responsive:true });

  // Supplier matrix
  const sup = d.supplier_matrix;
  const uniq = [...new Set(sup.map(r=>r["Product Supplied"]))];
  const traces = uniq.map((prod,i) => {
    const rows = sup.filter(r=>r["Product Supplied"]===prod);
    return {
      x:rows.map(r=>r["Procurement Cost (INR)"]),
      y:rows.map(r=>r["Minimum Order Quantity"]),
      mode:"markers", name:prod, type:"scatter",
      marker:{ size:rows.map(r=>Math.sqrt(r["Procurement Cost (INR)"])/3+8), color:CHART_COLORS[i%CHART_COLORS.length] },
      text:rows.map(r=>r["Supplier Name"]),
      hovertemplate:"%{text}<br>Cost: ₹%{x:,.0f}<br>MOQ: %{y}<extra></extra>",
    };
  });
  const avgCost = sup.reduce((a,r)=>a+r["Procurement Cost (INR)"],0)/sup.length;
  const avgMoq  = sup.reduce((a,r)=>a+r["Minimum Order Quantity"],0)/sup.length;
  Plotly.newPlot("chart-supplier", traces, {
    ...LAYOUT_BASE, title:"Supplier Matrix: Cost vs MOQ", height:420,
    xaxis:{title:"Procurement Cost (INR)"},
    yaxis:{title:"Minimum Order Quantity"},
    shapes:[
      {type:"line",x0:avgCost,x1:avgCost,y0:0,y1:1,yref:"paper",line:{dash:"dash",color:"#aaa"}},
      {type:"line",y0:avgMoq,y1:avgMoq,x0:0,x1:1,xref:"paper",line:{dash:"dash",color:"#aaa"}},
    ],
  }, { responsive:true });
}

// ══════════════════════════════════════════════════════════════
// TABS (Smart Inventory)
// ══════════════════════════════════════════════════════════════
function initTabs() {
  $$(".tab-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      const tabId = btn.dataset.tab;
      $$(".tab-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      $$(".tab-panel").forEach(p => p.classList.add("hidden"));
      const panel = $(`#${tabId}`);
      if (panel) panel.classList.remove("hidden");

      // Re-render charts when tab selected (Plotly needs visible container)
      if (tabId === "tab-abc" && _invData)    Plotly.Plots.resize("chart-abc");
      if (tabId === "tab-sup" && _invData)    Plotly.Plots.resize("chart-supplier");
    });
  });
}

// ══════════════════════════════════════════════════════════════
// FEFO
// ══════════════════════════════════════════════════════════════
async function runFEFO() {
  const pid  = $("#fefo-product").value;
  const days = parseInt($("#fefo-days").value, 10);

  showSpinner("Running FEFO simulation…");
  try {
    const d = await api("/api/fefo", {
      method: "POST",
      body: JSON.stringify({ product_id: pid, days }),
    });
    hideSpinner();

    $("#fefo-placeholder").classList.add("hidden");
    $("#fefo-results").classList.remove("hidden");

    // KPIs
    $("#fefo-kpis").innerHTML = [
      { label:"Predicted Demand",  value:`${fmt(d.predicted_demand)} units`, color:"#3498db", icon:"📦" },
      { label:"Projected Wastage", value:`${fmt(d.total_waste)} units`,      color:d.total_waste>0?"#e74c3c":"#4CAF50", icon:"⚠️" },
      { label:"Waste Rate",        value:`${d.waste_pct}%`,                  color:d.total_waste>0?"#f39c12":"#4CAF50", icon:"📉" },
    ].map(k=>`
      <div class="kpi-card" style="--card-color:${k.color}">
        <div class="kpi-icon">${k.icon}</div>
        <div class="kpi-label">${k.label}</div>
        <div class="kpi-value">${k.value}</div>
      </div>`).join("");

    // Alert
    const alertEl = $("#fefo-alert");
    if (d.total_waste > 0) {
      showAlert(alertEl, `⚠️ ${d.total_waste} units are projected to expire before sale.`, "warning");
    } else {
      showAlert(alertEl, "✅ No wastage predicted — all batches will be consumed in time.", "success");
    }

    // Chart
    if (d.breakdown.length > 0) {
      Plotly.newPlot("chart-fefo", [{
        x:d.breakdown.map(r=>r.Date), y:d.breakdown.map(r=>r.Wastage),
        type:"bar", marker:{color:"#e74c3c"}, name:"Wastage",
      }], { ...LAYOUT_BASE, title:"Daily Wastage Projection", height:280,
             yaxis:{title:"Units Wasted"} }, { responsive:true });
      buildTable($("#fefo-table-wrap"), d.breakdown, ["Date","Wastage"]);
    } else {
      document.getElementById("chart-fefo").innerHTML = "";
      document.getElementById("fefo-table-wrap").innerHTML = "";
    }

  } catch (e) {
    hideSpinner();
    alert("FEFO error: " + e.message);
  }
}

// ══════════════════════════════════════════════════════════════
// MODEL PERFORMANCE
// ══════════════════════════════════════════════════════════════
async function runModelPerf() {
  const n = parseInt($("#mp-n").value, 10);
  const prog = $("#mp-progress");
  const progInner = $("#mp-progress-inner");
  const resultsEl = $("#mp-results");

  prog.classList.remove("hidden");
  resultsEl.classList.add("hidden");
  progInner.style.width = "0%";

  // Fake incremental progress animation while request is in flight
  let pct = 0;
  const tick = setInterval(() => {
    pct = Math.min(pct + 8, 85);
    progInner.style.width = pct + "%";
  }, 300);

  showSpinner("Running model validation…");
  try {
    const d = await api("/api/model_performance", { method:"POST", body:JSON.stringify({ n }) });
    hideSpinner();
    clearInterval(tick);
    progInner.style.width = "100%";

    resultsEl.classList.remove("hidden");

    const avgMae = (d.results.reduce((a,r)=>a+r.MAE,0)/d.results.length).toFixed(2);
    showAlert($("#mp-avg"), `✅ Validation complete. Average MAE across ${n} products: ${avgMae}`, "success");

    buildTable($("#mp-table-wrap"), d.results, ["Product","MAE","RMSE","Grade"]);

    Plotly.newPlot("chart-mp", [
      { x:d.results.map(r=>r.Product), y:d.results.map(r=>r.MAE),  type:"bar", name:"MAE",  marker:{color:"#4CAF50"} },
      { x:d.results.map(r=>r.Product), y:d.results.map(r=>r.RMSE), type:"bar", name:"RMSE", marker:{color:"#e74c3c"} },
    ], { ...LAYOUT_BASE, barmode:"group", title:"MAE vs RMSE by Product", height:340 }, { responsive:true });

  } catch (e) {
    hideSpinner();
    clearInterval(tick);
    alert("Validation error: " + e.message);
  }
}

// ══════════════════════════════════════════════════════════════
// CHAT
// ══════════════════════════════════════════════════════════════
const CHIPS = [
  "Which products need reordering now?",
  "What are the top 5 products by revenue?",
  "Which batches are expiring soon?",
  "Who is the cheapest supplier?",
  "Compare revenue across store locations",
];

function initChat() {
  const chipsEl = $("#chat-chips");
  if (chipsEl.children.length === 0) {
    CHIPS.forEach(c => {
      const btn = document.createElement("button");
      btn.className = "chat-chip";
      btn.textContent = c;
      btn.addEventListener("click", () => sendChat(c));
      chipsEl.appendChild(btn);
    });
  }
}

function appendMsg(role, text) {
  const win = $("#chat-window");
  const div = document.createElement("div");
  div.className = `chat-msg ${role}`;
  div.innerHTML = `
    <div class="chat-label">${role === "user" ? "You" : "BakeryIQ AI"}</div>
    <div class="chat-bubble">${text.replace(/\n/g,"<br>")}</div>`;
  win.appendChild(div);
  win.scrollTop = win.scrollHeight;
  return div;
}

function showTyping() {
  const win = $("#chat-window");
  const div = document.createElement("div");
  div.className = "chat-msg assistant chat-typing";
  div.id = "typing-indicator";
  div.innerHTML = `<div class="chat-bubble"><span class="dot"></span><span class="dot"></span><span class="dot"></span></div>`;
  win.appendChild(div);
  win.scrollTop = win.scrollHeight;
}

function removeTyping() {
  const el = $("#typing-indicator");
  if (el) el.remove();
}

async function sendChat(message) {
  const errEl  = $("#chat-error");
  const apiKey = $("#chat-api-key").value.trim();

  if (!apiKey) {
    showAlert(errEl, "Please enter your Anthropic API key above.", "error");
    return;
  }
  localStorage.setItem("bakery_api_key", apiKey);
  state.chatKey = apiKey;

  hideAlert(errEl);
  $("#chat-input").value = "";

  appendMsg("user", message);
  showTyping();

  try {
    const d = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message, api_key: apiKey }),
    });
    removeTyping();
    appendMsg("assistant", d.reply);
  } catch (e) {
    removeTyping();
    showAlert(errEl, "Chat error: " + e.message, "error");
  }
}

async function clearChat() {
  await api("/api/chat/clear", { method:"POST" }).catch(()=>{});
  $("#chat-window").innerHTML = "";
  hideAlert($("#chat-error"));
}

// ══════════════════════════════════════════════════════════════
// SIDEBAR COLLAPSE
// ══════════════════════════════════════════════════════════════
function toggleSidebar() {
  $("#sidebar").classList.toggle("collapsed");
}

// ══════════════════════════════════════════════════════════════
// EVENTS
// ══════════════════════════════════════════════════════════════
document.addEventListener("DOMContentLoaded", () => {

  // ── Login
  $("#btn-login").addEventListener("click", doLogin);
  ["#inp-username","#inp-password"].forEach(sel =>
    $(sel).addEventListener("keydown", e => { if (e.key === "Enter") doLogin(); })
  );

  // ── App
  $("#btn-signout").addEventListener("click", doLogout);
  $("#btn-toggle-sidebar").addEventListener("click", toggleSidebar);

  // ── Upload
  $$(".hidden-input").forEach(inp => {
    inp.addEventListener("change", () => {
      const lbl = $(`label[for="${inp.id}"]`);
      if (lbl) lbl.classList.toggle("has-file", !!inp.files[0]);
    });
  });
  $("#btn-upload").addEventListener("click", doUpload);

  // ── Forecasting
  $("#fc-days").addEventListener("input", () => {
    $("#fc-days-val").textContent = $("#fc-days").value;
  });
  $("#btn-run-forecast").addEventListener("click", runForecast);

  // ── FEFO
  $("#fefo-days").addEventListener("input", () => {
    $("#fefo-days-val").textContent = $("#fefo-days").value;
  });
  $("#btn-run-fefo").addEventListener("click", runFEFO);

  // ── Model performance
  $("#mp-n").addEventListener("input", () => {
    $("#mp-n-val").textContent = $("#mp-n").value;
  });
  $("#btn-run-validation").addEventListener("click", runModelPerf);

  // ── Chat
  $("#btn-chat-send").addEventListener("click", () => {
    const msg = $("#chat-input").value.trim();
    if (msg) sendChat(msg);
  });
  $("#chat-input").addEventListener("keydown", e => {
    if (e.key === "Enter") { const msg = $("#chat-input").value.trim(); if (msg) sendChat(msg); }
  });
  $("#btn-chat-clear").addEventListener("click", clearChat);

  // ── Tabs
  initTabs();

  // ── Window resize — re-layout all Plotly charts
  window.addEventListener("resize", () => {
    $$(".chart-card").forEach(el => {
      if (el.id && el.querySelector(".plotly")) Plotly.Plots.resize(el.id);
    });
  });

  // ── Bootstrap
  checkAuth();
});
