let searchDebounce = null;

(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  await search("");
  await loadMarketStatus();

  document.getElementById("searchInput").addEventListener("input", (e) => {
    clearTimeout(searchDebounce);
    const q = e.target.value;
    searchDebounce = setTimeout(() => search(q), 300);
  });
})();

async function loadMarketStatus() {
  try {
    const res = await Api.get("/market/status");
    document.getElementById("marketStatusBadge").innerHTML = Badges.marketStatus(res.data.status);
  } catch (_e) {
    /* non-critical */
  }
}

async function search(query) {
  const el = document.getElementById("stockResults");
  el.innerHTML = `<div class="loading-state"><div class="spinner"></div></div>`;
  try {
    const res = await Api.get(`/stocks/search?q=${encodeURIComponent(query)}`);
    const results = res.data.results;
    if (!results.length) {
      el.innerHTML = UI.empty("No stocks found matching your search.");
      return;
    }
    el.innerHTML = results
      .map((s) => {
        const cls = s.change >= 0 ? "text-success" : "text-danger";
        const sign = s.change >= 0 ? "+" : "";
        return `
        <div class="market-tile" onclick="window.location.href='stock-detail.html?symbol=${s.symbol}'">
          <div>
            <strong>${s.symbol}</strong> <span class="text-muted">${s.exchange}</span>
            <div class="text-muted" style="font-size:12px;">${s.company}</div>
          </div>
          <div style="text-align:right;">
            <div>${formatCurrency(s.price)}</div>
            <div class="${cls}" style="font-size:12px;">${sign}${s.change} (${sign}${s.changePercent}%)</div>
            <div style="margin-top:4px;">${Badges.dataSource(s.dataSource)}</div>
          </div>
        </div>`;
      })
      .join("");
  } catch (err) {
    el.innerHTML = UI.error(err.message);
  }
}
