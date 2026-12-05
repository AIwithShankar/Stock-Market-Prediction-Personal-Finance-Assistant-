(async function () {
  const admin = requireAdmin();
  if (!admin) return;
  document.getElementById("topbarUser").textContent = admin.name;

  await loadDashboard();
})();

async function loadDashboard() {
  const statCards = document.getElementById("statCards");
  const marketBody = document.getElementById("marketStatusBody");
  statCards.innerHTML = UI.spinner();
  marketBody.innerHTML = "";

  try {
    const res = await Api.get("/admin/dashboard");
    const { totals, charts, marketDataStatus } = res.data;
    renderStatCards(totals);
    renderMarketStatus(marketDataStatus);
    renderTable("userGrowthTable", ["Date", "Count"], charts.userGrowth, (row) => [row._id, row.count]);
    renderTable("riskDistributionTable", ["Risk Level", "Count"], charts.riskDistribution, (row) => [
      Badges.risk(row._id),
      row.count,
    ]);
    renderTable(
      "predictionDistributionTable",
      ["Symbol", "Count", "Avg Expected Change (%)"],
      charts.predictionDistribution,
      (row) => [row._id, row.count, row.avgExpectedChange != null ? `${row.avgExpectedChange}%` : "N/A"]
    );
    renderTable("expenseBreakdownTable", ["Category", "Total"], charts.expenseBreakdown, (row) => [
      row._id,
      formatCurrency(row.total),
    ]);
    renderTable("mostSearchedTable", ["Symbol", "Watchers"], charts.mostSearchedStocks, (row) => [
      row._id,
      row.watchers,
    ]);
  } catch (err) {
    statCards.innerHTML = UI.error(err.message);
    marketBody.innerHTML = UI.error("Could not load market data status.");
  }
}

function renderStatCards(totals) {
  const cards = [
    { label: "Total Users", value: totals.totalUsers },
    { label: "Active Users", value: totals.activeUsers },
    { label: "Total Expenses", value: totals.totalExpenses },
    { label: "Investment Value", value: formatCurrency(totals.investmentValue) },
    { label: "Total Predictions", value: totals.totalPredictions },
    { label: "High-Risk Predictions", value: totals.highRiskPredictions },
  ];
  document.getElementById("statCards").innerHTML = cards
    .map(
      (c) => `
    <div class="stat-card">
      <div class="stat-label">${c.label}</div>
      <div class="stat-value">${c.value}</div>
    </div>`
    )
    .join("");
}

function renderMarketStatus(status) {
  const modeCls = status.mode === "LIVE" ? "badge-success" : "badge-info";
  document.getElementById("marketStatusBody").innerHTML = `
    <div class="form-row" style="flex-wrap: wrap; align-items: center; margin-bottom: 12px;">
      <div class="stat-card" style="flex: 1;">
        <div class="stat-label">Provider</div>
        <div class="stat-value" style="font-size: 16px;">${status.provider}</div>
      </div>
      <div class="stat-card" style="flex: 1;">
        <div class="stat-label">Mode</div>
        <div class="stat-value" style="font-size: 16px;"><span class="badge ${modeCls}">${status.mode}</span></div>
      </div>
      <div class="stat-card" style="flex: 1;">
        <div class="stat-label">Cached Quotes</div>
        <div class="stat-value" style="font-size: 16px;">${status.cachedQuotes}</div>
      </div>
    </div>
    <div style="display: flex; gap: 10px; flex-wrap: wrap;">
      <button class="btn btn-secondary" id="testConnectionBtn">Test API Connection</button>
      <button class="btn btn-secondary" id="refreshDataBtn">Refresh Market Data</button>
    </div>
  `;

  document.getElementById("testConnectionBtn").addEventListener("click", testConnection);
  document.getElementById("refreshDataBtn").addEventListener("click", refreshMarketData);
}

async function testConnection() {
  const btn = document.getElementById("testConnectionBtn");
  btn.disabled = true;
  const originalText = btn.textContent;
  btn.textContent = "Testing...";
  try {
    const res = await Api.post("/admin/market/test-connection");
    const ok = res.data.ok;
    Toast.show(ok ? "Connection test succeeded." : "Connection test failed: no data returned.", ok ? "success" : "error");
  } catch (err) {
    Toast.show(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
}

async function refreshMarketData() {
  const btn = document.getElementById("refreshDataBtn");
  btn.disabled = true;
  const originalText = btn.textContent;
  btn.textContent = "Refreshing...";
  try {
    await loadDashboard();
    Toast.show("Market data refreshed.", "success");
  } catch (err) {
    Toast.show(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
}

function renderTable(elementId, headers, rows, rowMapper) {
  const el = document.getElementById(elementId);
  if (!rows || rows.length === 0) {
    el.innerHTML = UI.empty("No data available.");
    return;
  }
  el.innerHTML = `
    <div class="table-wrapper">
      <table class="data-table">
        <thead>
          <tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr>
        </thead>
        <tbody>
          ${rows
            .map((row) => `<tr>${rowMapper(row).map((cell) => `<td>${cell}</td>`).join("")}</tr>`)
            .join("")}
        </tbody>
      </table>
    </div>
  `;
}
