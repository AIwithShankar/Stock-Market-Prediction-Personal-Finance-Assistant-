let currentSymbol = null;
let currentRange = "1M";
let priceChartInstance = null;
let latestQuote = null;
let watchlistState = new Set();

(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  const params = new URLSearchParams(window.location.search);
  currentSymbol = (params.get("symbol") || "").toUpperCase();
  if (!currentSymbol) {
    document.getElementById("headerCard").innerHTML = UI.error("No stock symbol specified.");
    return;
  }

  await loadWatchlistState();
  await loadQuote();
  await loadHistory(currentRange);
  await loadNews();

  document.getElementById("rangeChips").addEventListener("click", (e) => {
    if (!e.target.dataset.range) return;
    document.querySelectorAll("#rangeChips .chip").forEach((c) => c.classList.remove("active"));
    e.target.classList.add("active");
    currentRange = e.target.dataset.range;
    loadHistory(currentRange);
  });

  document.getElementById("generatePredictionBtn").addEventListener("click", generatePrediction);
  document.getElementById("watchlistBtn").addEventListener("click", toggleWatchlist);
  document.getElementById("portfolioBtn").addEventListener("click", openPortfolioModal);
  document.getElementById("pfCancelBtn").addEventListener("click", closePortfolioModal);
  document.getElementById("pfConfirmBtn").addEventListener("click", submitPortfolio);

  setInterval(loadQuote, 20000); // auto-refresh quote periodically without hammering the API
})();

async function loadWatchlistState() {
  try {
    const res = await Api.get("/watchlist");
    watchlistState = new Set(res.data.watchlist.map((w) => w.symbol));
  } catch (_e) {
    /* non-critical */
  }
}

async function loadQuote() {
  try {
    const res = await Api.get(`/stocks/${currentSymbol}`);
    latestQuote = res.data.quote;
    renderHeader(res.data.quote);
    renderStats(res.data.quote);
    renderCompanyInfo(res.data.profile);
    updateWatchlistButton();
  } catch (err) {
    document.getElementById("headerCard").innerHTML = UI.error(err.message);
  }
}

function renderHeader(q) {
  const cls = q.change >= 0 ? "text-success" : "text-danger";
  const sign = q.change >= 0 ? "+" : "";
  document.getElementById("headerCard").innerHTML = `
    <h2>${currentSymbol}</h2>
    <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
      ${Badges.marketStatus(q.marketStatus)} ${Badges.dataSource(q.dataSource)}
    </div>
    <div class="stock-price-header">
      <span class="price">${formatCurrency(q.price)}</span>
      <span class="change ${cls}">${sign}${formatCurrency(q.change)} (${sign}${q.changePercent}%)</span>
    </div>
    <div class="text-muted" style="font-size:12px;">Last Updated: ${q.lastUpdated}${q.cacheAgeSeconds ? ` (cached ${q.cacheAgeSeconds}s ago)` : ""}</div>
  `;
}

function renderStats(q) {
  const items = [
    { label: "Open", value: formatCurrency(q.open) },
    { label: "High", value: formatCurrency(q.high) },
    { label: "Low", value: formatCurrency(q.low) },
    { label: "Previous Close", value: formatCurrency(q.previousClose) },
    { label: "Volume", value: q.volume ? q.volume.toLocaleString("en-IN") : "N/A" },
  ];
  document.getElementById("statsGrid").innerHTML = items
    .map((i) => `<div class="stat-item"><div class="label">${i.label}</div><div class="value">${i.value}</div></div>`)
    .join("");
}

function renderCompanyInfo(p) {
  if (!p || p.dataSource === "UNAVAILABLE") {
    document.getElementById("companyInfo").innerHTML = UI.empty("Company information is unavailable.");
    return;
  }
  const items = [
    { label: "Sector", value: p.sector || "N/A" },
    { label: "Industry", value: p.industry || "N/A" },
    { label: "52 Week High", value: p.weekHigh52 ? formatCurrency(p.weekHigh52) : "N/A" },
    { label: "52 Week Low", value: p.weekLow52 ? formatCurrency(p.weekLow52) : "N/A" },
    { label: "Avg Volume", value: p.avgVolume ? p.avgVolume.toLocaleString("en-IN") : "N/A" },
    { label: "Market Cap", value: p.marketCap || "N/A" },
    { label: "P/E", value: p.peRatio || "N/A" },
    { label: "EPS", value: p.eps || "N/A" },
    { label: "Dividend Yield", value: p.dividendYield || "N/A" },
    { label: "Beta", value: p.beta || "N/A" },
  ];
  document.getElementById("companyInfo").innerHTML = items
    .map((i) => `<div class="stat-item"><div class="label">${i.label}</div><div class="value">${i.value}</div></div>`)
    .join("");
}

async function loadHistory(range) {
  try {
    const res = await Api.get(`/stocks/${currentSymbol}/history?range=${range}&interval=1D`);
    renderChart(res.data.history);
  } catch (err) {
    Toast.show("Could not load chart data.", "error");
  }
}

function renderChart(history) {
  if (typeof Chart === "undefined") return; // Chart.js failed to load (e.g. no network); fail gracefully
  const labels = history.candles.map((c) => c.date || c.time);
  const prices = history.candles.map((c) => c.close);

  const ctx = document.getElementById("priceChart").getContext("2d");
  if (priceChartInstance) priceChartInstance.destroy();
  priceChartInstance = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: `${currentSymbol} (${history.dataSource})`,
          data: prices,
          borderColor: "#4f6df5",
          backgroundColor: "rgba(79,109,245,0.08)",
          fill: true,
          tension: 0.25,
          pointRadius: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: true } },
      scales: { x: { ticks: { maxTicksLimit: 8 } } },
    },
  });
}

async function loadNews() {
  try {
    const res = await Api.get(`/stocks/${currentSymbol}/news`);
    const articles = res.data.news;
    if (!articles.length) {
      document.getElementById("newsCard").classList.add("hidden");
      return;
    }
    document.getElementById("newsSection").innerHTML = articles
      .map(
        (a) => `<div class="news-card"><a href="${a.url}" target="_blank" rel="noopener">${a.headline}</a>
        <div class="source">${a.source} · ${a.publishedAt}</div></div>`
      )
      .join("");
  } catch (_e) {
    document.getElementById("newsCard").classList.add("hidden");
  }
}

async function generatePrediction() {
  const btn = document.getElementById("generatePredictionBtn");
  btn.disabled = true;
  btn.textContent = "Generating...";
  const section = document.getElementById("predictionSection");
  section.innerHTML = `<div class="loading-state"><div class="spinner"></div></div>`;
  try {
    const res = await Api.post("/predictions", { symbol: currentSymbol, horizon: 7 });
    const p = res.data;
    const warningHtml = p.warning
      ? `<div class="alert alert-danger">🔴 <strong>POTENTIAL DOWNSIDE WARNING</strong><br/>${p.warning_message}</div>`
      : `<div class="alert alert-info">${p.warning_message}</div>`;

    section.innerHTML = `
      ${warningHtml}
      <div class="prediction-result-grid">
        <div>
          <div class="text-muted" style="font-size:12px;">Predicted Price (${p.horizon}-day)</div>
          <div class="prediction-big-number">${formatCurrency(p.predicted_price)}</div>
          ${Badges.direction(p.direction)}
        </div>
        <div>
          <div class="text-muted" style="font-size:12px;">Expected Change</div>
          <div class="prediction-big-number ${p.expected_change_percent >= 0 ? "text-success" : "text-danger"}">${p.expected_change_percent}%</div>
        </div>
        <div>
          <div class="text-muted" style="font-size:12px;">Risk Level</div>
          <div style="margin-top:6px;">${Badges.risk(p.risk_level)} <span class="text-muted">(${p.risk_score}/100)</span></div>
        </div>
        <div>
          <div class="text-muted" style="font-size:12px;">Model Confidence</div>
          <div class="prediction-big-number">${p.model_confidence}%</div>
        </div>
      </div>
      <div class="text-muted" style="font-size:11px; margin-top:12px;">
        Data source: ${p.data_source} · Last updated: ${p.last_updated}. This is an estimate, not guaranteed. Predictions may be inaccurate.
      </div>
      <button class="btn btn-secondary btn-sm" style="margin-top:10px;" onclick="generatePrediction()">Regenerate</button>
    `;
  } catch (err) {
    section.innerHTML = `${UI.error(err.message)}<button class="btn btn-primary" id="generatePredictionBtn2" onclick="generatePrediction()">Retry</button>`;
  } finally {
    btn.disabled = false;
  }
}

function updateWatchlistButton() {
  const btn = document.getElementById("watchlistBtn");
  if (watchlistState.has(currentSymbol)) {
    btn.textContent = "★ Remove from Watchlist";
  } else {
    btn.textContent = "☆ Add to Watchlist";
  }
}

async function toggleWatchlist() {
  try {
    if (watchlistState.has(currentSymbol)) {
      await Api.delete(`/watchlist/${currentSymbol}`);
      watchlistState.delete(currentSymbol);
      Toast.show("Removed from watchlist", "success");
    } else {
      await Api.post("/watchlist", { symbol: currentSymbol });
      watchlistState.add(currentSymbol);
      Toast.show("Added to watchlist", "success");
    }
    updateWatchlistButton();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}

function openPortfolioModal() {
  document.getElementById("pfQuantity").value = "";
  document.getElementById("pfBuyPrice").value = latestQuote ? latestQuote.price : "";
  document.getElementById("pfDate").valueAsDate = new Date();
  document.getElementById("pfWarning").innerHTML = "";
  document.getElementById("portfolioModal").classList.remove("hidden");
}

function closePortfolioModal() {
  document.getElementById("portfolioModal").classList.add("hidden");
}

async function submitPortfolio(acknowledge = false) {
  const payload = {
    symbol: currentSymbol,
    quantity: parseFloat(document.getElementById("pfQuantity").value),
    buyPrice: parseFloat(document.getElementById("pfBuyPrice").value),
    purchaseDate: document.getElementById("pfDate").value,
    acknowledgeWarning: acknowledge,
  };
  if (!payload.quantity || !payload.buyPrice || !payload.purchaseDate) {
    Toast.show("Please fill in all fields.", "error");
    return;
  }
  try {
    const res = await Api.post("/portfolio", payload);
    if (res.data.requiresAcknowledgement) {
      document.getElementById("pfWarning").innerHTML = `
        <div class="alert alert-warning">⚠️ <strong>STUDENT BUDGET WARNING</strong><br/>${res.data.affordability.warning_message}</div>
        <button class="btn btn-danger btn-block" onclick="submitPortfolio(true)">I understand, add anyway</button>
      `;
      return;
    }
    Toast.show("Added to virtual portfolio", "success");
    closePortfolioModal();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}
