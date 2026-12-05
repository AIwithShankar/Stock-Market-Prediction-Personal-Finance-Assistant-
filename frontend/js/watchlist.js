(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");
  await loadWatchlist();
  setInterval(loadWatchlist, 30000);
})();

async function loadWatchlist() {
  const el = document.getElementById("watchlistTable");
  try {
    const res = await Api.get("/watchlist");
    const items = res.data.watchlist;
    if (!items.length) {
      el.innerHTML = UI.empty("Your watchlist is empty.");
      return;
    }
    el.innerHTML = `
      <div class="table-wrapper"><table class="data-table">
        <thead><tr><th>Symbol</th><th>Price</th><th>Change</th><th>Prediction</th><th>Risk</th><th>Source</th><th>Actions</th></tr></thead>
        <tbody>
          ${items
            .map((w) => {
              const cls = w.change >= 0 ? "text-success" : "text-danger";
              const sign = w.change >= 0 ? "+" : "";
              return `<tr>
                <td><a href="stock-detail.html?symbol=${w.symbol}">${w.symbol}</a></td>
                <td>${formatCurrency(w.price)}</td>
                <td class="${cls}">${sign}${w.changePercent}%</td>
                <td>${w.prediction ? Badges.direction(w.prediction.direction) : "-"}</td>
                <td>${w.prediction ? Badges.risk(w.prediction.riskLevel) : "-"}</td>
                <td>${Badges.dataSource(w.dataSource)}</td>
                <td><button class="btn btn-danger btn-sm" onclick="removeFromWatchlist('${w.symbol}')">Remove</button></td>
              </tr>`;
            })
            .join("")}
        </tbody>
      </table></div>`;
  } catch (err) {
    el.innerHTML = UI.error(err.message);
  }
}

async function removeFromWatchlist(symbol) {
  try {
    await Api.delete(`/watchlist/${symbol}`);
    Toast.show("Removed from watchlist", "success");
    await loadWatchlist();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}
