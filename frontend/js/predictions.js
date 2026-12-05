(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  await loadHistory();
  document.getElementById("generateBtn").addEventListener("click", generate);
})();

async function generate() {
  const symbol = document.getElementById("symbolSelect").value;
  const horizon = parseInt(document.getElementById("horizonSelect").value, 10);
  const btn = document.getElementById("generateBtn");
  const resultCard = document.getElementById("resultCard");
  btn.disabled = true;
  resultCard.innerHTML = `<div class="loading-state"><div class="spinner"></div></div>`;
  try {
    const res = await Api.post("/predictions", { symbol, horizon });
    const p = res.data;
    const warningHtml = p.warning
      ? `<div class="alert alert-danger">🔴 <strong>POTENTIAL LOSS WARNING</strong><br/>${p.warning_message}</div>`
      : `<div class="alert alert-info">${p.warning_message}</div>`;

    resultCard.innerHTML = `
      <h3 class="section-title">${p.symbol} — ${p.horizon}-Day Prediction</h3>
      <div class="text-muted" style="font-size:12px;">Current Price: ${formatCurrency(p.current_price)} · ${p.data_source} · ${p.last_updated}</div>
      ${warningHtml}
      <div class="prediction-result-grid">
        <div><div class="text-muted" style="font-size:12px;">Predicted Price</div><div class="prediction-big-number">${formatCurrency(p.predicted_price)}</div></div>
        <div><div class="text-muted" style="font-size:12px;">Expected Change</div><div class="prediction-big-number ${p.expected_change_percent >= 0 ? "text-success" : "text-danger"}">${p.expected_change_percent}%</div></div>
        <div><div class="text-muted" style="font-size:12px;">Direction</div>${Badges.direction(p.direction)}</div>
        <div><div class="text-muted" style="font-size:12px;">Risk</div>${Badges.risk(p.risk_level)} <span class="text-muted">(${p.risk_score}/100)</span></div>
        <div><div class="text-muted" style="font-size:12px;">Model Confidence</div><div class="prediction-big-number">${p.model_confidence}%</div></div>
        <div><div class="text-muted" style="font-size:12px;">Potential Downside</div><div class="prediction-big-number text-danger">${p.potential_loss_percent}%</div></div>
      </div>
      <a class="btn btn-secondary btn-sm" style="margin-top:14px;" href="stock-detail.html?symbol=${p.symbol}">View Full Stock Detail →</a>
    `;
    await loadHistory();
  } catch (err) {
    resultCard.innerHTML = UI.error(err.message);
  } finally {
    btn.disabled = false;
  }
}

async function loadHistory() {
  const el = document.getElementById("historyList");
  try {
    const res = await Api.get("/predictions/history");
    const items = res.data.predictions;
    if (!items.length) {
      el.innerHTML = UI.empty("No predictions available yet.");
      return;
    }
    el.innerHTML = `
      <div class="table-wrapper"><table class="data-table">
        <thead><tr><th>Date</th><th>Symbol</th><th>Current</th><th>Predicted</th><th>Change %</th><th>Direction</th><th>Risk</th></tr></thead>
        <tbody>
          ${items
            .map(
              (p) => `<tr>
                <td>${new Date(p.createdAt).toLocaleString()}</td>
                <td>${p.symbol}</td>
                <td>${formatCurrency(p.currentPrice)}</td>
                <td>${formatCurrency(p.predictedPrice)}</td>
                <td class="${p.expectedChangePercent >= 0 ? "text-success" : "text-danger"}">${p.expectedChangePercent}%</td>
                <td>${Badges.direction(p.direction)}</td>
                <td>${Badges.risk(p.riskLevel)}</td>
              </tr>`
            )
            .join("")}
        </tbody>
      </table></div>`;
  } catch (err) {
    el.innerHTML = UI.error(err.message);
  }
}
