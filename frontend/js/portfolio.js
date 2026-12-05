(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");
  await loadPortfolio();
})();

async function loadPortfolio() {
  try {
    const res = await Api.get("/portfolio");
    renderSummary(res.data);
    renderWarnings(res.data.concentrationWarnings);
    renderHoldings(res.data.holdings);
  } catch (err) {
    document.getElementById("holdingsList").innerHTML = UI.error(err.message);
  }
}

function renderSummary(data) {
  const cards = [
    { label: "Total Investment", value: formatCurrency(data.totalInvestment) },
    { label: "Current Value", value: formatCurrency(data.totalCurrentValue) },
    {
      label: "Total P/L",
      value: formatCurrency(data.totalProfitLoss),
      cls: data.totalProfitLoss >= 0 ? "text-success" : "text-danger",
    },
  ];
  document.getElementById("portfolioSummary").innerHTML = cards
    .map((c) => `<div class="stat-card"><div class="stat-label">${c.label}</div><div class="stat-value ${c.cls || ""}">${c.value}</div></div>`)
    .join("");
}

function renderWarnings(warnings) {
  const el = document.getElementById("concentrationWarnings");
  if (!warnings || !warnings.length) {
    el.innerHTML = "";
    return;
  }
  el.innerHTML = warnings
    .map((w) => `<div class="alert alert-warning">⚠️ <strong>HIGH PORTFOLIO CONCENTRATION</strong> — ${w.symbol} makes up ${w.concentration_percent}% of your portfolio. ${w.warning_message}</div>`)
    .join("");
}

function renderHoldings(holdings) {
  const el = document.getElementById("holdingsList");
  if (!holdings.length) {
    el.innerHTML = UI.empty("Your virtual portfolio is empty.");
    return;
  }
  el.innerHTML = holdings
    .map((h) => {
      const plCls = h.profitLoss === null ? "" : h.profitLoss >= 0 ? "text-success" : "text-danger";
      return `
      <div class="holding-card">
        <div class="holding-card-top">
          <span class="holding-symbol">${h.symbol}</span>
          <div>
            ${Badges.dataSource(h.dataSource)}
            <button class="btn btn-danger btn-sm" onclick="removeHolding('${h.id}')">Remove</button>
          </div>
        </div>
        <div class="holding-grid">
          <div><div class="label">Quantity</div><div class="value">${h.quantity}</div></div>
          <div><div class="label">Avg Buy Price</div><div class="value">${formatCurrency(h.buyPrice)}</div></div>
          <div><div class="label">Current Price</div><div class="value">${h.currentPrice !== null ? formatCurrency(h.currentPrice) : "N/A"}</div></div>
          <div><div class="label">Investment</div><div class="value">${formatCurrency(h.investmentValue)}</div></div>
          <div><div class="label">Current Value</div><div class="value">${h.currentValue !== null ? formatCurrency(h.currentValue) : "N/A"}</div></div>
          <div><div class="label">P/L</div><div class="value ${plCls}">${h.profitLoss !== null ? formatCurrency(h.profitLoss) : "Unavailable"}</div></div>
          <div><div class="label">Return</div><div class="value ${plCls}">${h.returnPercent !== null ? h.returnPercent + "%" : "Unavailable"}</div></div>
        </div>
      </div>`;
    })
    .join("");
}

function removeHolding(id) {
  Modal.confirm({
    title: "Remove holding?",
    message: "This will remove the holding from your virtual portfolio.",
    confirmText: "Remove",
    onConfirm: async () => {
      try {
        await Api.delete(`/portfolio/${id}`);
        Toast.show("Removed from virtual portfolio", "success");
        await loadPortfolio();
      } catch (err) {
        Toast.show(err.message, "error");
      }
    },
  });
}
