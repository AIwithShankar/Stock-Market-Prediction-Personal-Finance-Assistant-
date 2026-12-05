(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  await loadBudget();

  document.getElementById("budgetForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("saveBudgetBtn");
    btn.disabled = true;
    try {
      await Api.post("/budget", {
        monthlyIncome: parseFloat(document.getElementById("monthlyIncome").value),
        monthlyBudget: parseFloat(document.getElementById("monthlyBudget").value),
      });
      Toast.show("Budget saved successfully", "success");
      await loadBudget();
    } catch (err) {
      Toast.show(err.message, "error");
    } finally {
      btn.disabled = false;
    }
  });
})();

async function loadBudget() {
  try {
    const res = await Api.get("/budget");
    const data = res.data;

    if (data.budget) {
      document.getElementById("monthlyIncome").value = data.budget.monthlyIncome;
      document.getElementById("monthlyBudget").value = data.budget.monthlyBudget;
    }

    renderSummary(data);
    renderCategories(data.categoryBreakdown);
  } catch (err) {
    document.getElementById("budgetSummaryCard").innerHTML = UI.error(err.message);
  }
}

function renderSummary(data) {
  const pct = Math.min(100, data.budgetUtilization || 0);
  const barClass = pct >= 100 ? "danger" : pct >= 80 ? "warning" : "";
  let warningHtml = "";
  if (data.warning && data.warning.message) {
    const alertClass = data.warning.level === "exceeded" ? "alert-danger" : "alert-warning";
    warningHtml = `<div class="alert ${alertClass}">${data.warning.message}</div>`;
  }

  document.getElementById("budgetSummaryCard").innerHTML = `
    <h3 class="section-title">This Month's Summary</h3>
    ${warningHtml}
    <div class="progress-bar"><div class="progress-bar-fill ${barClass}" style="width:${pct}%;"></div></div>
    <div class="text-muted" style="font-size:12px;margin-bottom:16px;">${pct}% of budget used</div>
    <div class="category-row"><span>Total Income</span><strong>${formatCurrency(data.totalIncome)}</strong></div>
    <div class="category-row"><span>Total Expenses</span><strong>${formatCurrency(data.totalExpenses)}</strong></div>
    <div class="category-row"><span>Remaining Balance</span><strong>${formatCurrency(data.remainingBalance)}</strong></div>
    <div class="category-row"><span>Savings</span><strong>${formatCurrency(data.savings)} (${data.savingsPercent}%)</strong></div>
  `;
}

function renderCategories(breakdown) {
  const el = document.getElementById("categoryBreakdown");
  const entries = Object.entries(breakdown || {});
  if (entries.every(([, v]) => v === 0)) {
    el.innerHTML = UI.empty("No expenses logged yet this month.");
    return;
  }
  el.innerHTML = entries
    .map(([cat, amount]) => `<div class="category-row"><span>${cat}</span><strong>${formatCurrency(amount)}</strong></div>`)
    .join("");
}
