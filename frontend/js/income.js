(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  document.getElementById("date").valueAsDate = new Date();
  await loadIncome();

  document.getElementById("incomeForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("addIncomeBtn");
    btn.disabled = true;
    try {
      await Api.post("/income", {
        amount: parseFloat(document.getElementById("amount").value),
        source: document.getElementById("source").value,
        date: document.getElementById("date").value,
        description: document.getElementById("description").value,
      });
      Toast.show("Income added successfully", "success");
      document.getElementById("incomeForm").reset();
      document.getElementById("date").valueAsDate = new Date();
      await loadIncome();
    } catch (err) {
      Toast.show(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
})();

async function loadIncome() {
  const el = document.getElementById("incomeList");
  try {
    const res = await Api.get("/income");
    const items = res.data.income;
    if (!items.length) {
      el.innerHTML = UI.empty("You haven't logged any income yet.");
      return;
    }
    el.innerHTML = `
      <div class="table-wrapper"><table class="data-table">
        <thead><tr><th>Date</th><th>Source</th><th>Description</th><th>Amount</th></tr></thead>
        <tbody>
          ${items
            .map(
              (i) => `<tr><td>${i.date}</td><td>${i.source}</td><td>${i.description || "-"}</td><td>${formatCurrency(i.amount)}</td></tr>`
            )
            .join("")}
        </tbody>
      </table></div>`;
  } catch (err) {
    el.innerHTML = UI.error(err.message);
  }
}
