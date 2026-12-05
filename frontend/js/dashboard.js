(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  try {
    const res = await Api.get("/dashboard");
    const { summary, marketOverview, marketStatus } = res.data;
    renderStatCards(summary);
    renderMarketOverview(marketOverview);
    renderHealth(summary.financialHealth);
    document.getElementById("marketStatusBadge").innerHTML = Badges.marketStatus(marketStatus.status);
  } catch (err) {
    document.getElementById("statCards").innerHTML = UI.error(err.message);
    document.getElementById("marketOverview").innerHTML = UI.error("Could not load market data.");
  }
})();

function renderStatCards(s) {
  const cards = [
    { label: "Monthly Income", value: formatCurrency(s.monthlyIncome) },
    { label: "Total Expenses", value: formatCurrency(s.totalExpenses) },
    { label: "Available Balance", value: formatCurrency(s.availableBalance) },
    { label: "Savings", value: formatCurrency(s.savings) },
    { label: "Investment Value", value: formatCurrency(s.investmentValue) },
    {
      label: "Portfolio P/L",
      value: formatCurrency(s.portfolioPL),
      cls: s.portfolioPL >= 0 ? "text-success" : "text-danger",
    },
    { label: "Budget Utilization", value: `${s.budgetUtilization}%` },
    { label: "Financial Health", value: `${s.financialHealth.score}/100` },
  ];

  document.getElementById("statCards").innerHTML = cards
    .map(
      (c) => `
    <div class="stat-card">
      <div class="stat-label">${c.label}</div>
      <div class="stat-value ${c.cls || ""}">${c.value}</div>
    </div>`
    )
    .join("");
}

function renderMarketOverview(stocks) {
  const el = document.getElementById("marketOverview");
  if (!stocks || stocks.length === 0) {
    el.innerHTML = UI.empty("No market data available right now.");
    return;
  }
  el.innerHTML = stocks
    .map((s) => {
      const cls = s.change >= 0 ? "text-success" : "text-danger";
      const sign = s.change >= 0 ? "+" : "";
      return `
      <div class="market-tile" onclick="window.location.href='stock-detail.html?symbol=${s.symbol}'">
        <div>
          <strong>${s.symbol}</strong>
          <div class="text-muted" style="font-size:11px;">${s.dataSource}</div>
        </div>
        <div style="text-align:right;">
          <div>${formatCurrency(s.price)}</div>
          <div class="${cls}" style="font-size:12px;">${sign}${s.changePercent}%</div>
        </div>
      </div>`;
    })
    .join("");
}

function renderHealth(health) {
  const pct = Math.max(0, Math.min(100, health.score));
  const color = pct >= 80 ? "var(--success)" : pct >= 60 ? "var(--primary)" : pct >= 40 ? "var(--warning)" : "var(--danger)";
  document.getElementById("healthWidget").innerHTML = `
    <div class="health-ring" style="--pct:${pct}; background: conic-gradient(${color} calc(var(--pct) * 1%), var(--border) 0);">
      <span>${pct}</span>
    </div>
    <div>
      <div style="font-weight:700;">${health.label}</div>
      <ul class="recommendation-list">
        ${health.recommendations.map((r) => `<li>${r}</li>`).join("")}
      </ul>
      <div class="text-muted" style="font-size:11px;">Educational indicator only. Not a scientifically validated score.</div>
    </div>
  `;
}
