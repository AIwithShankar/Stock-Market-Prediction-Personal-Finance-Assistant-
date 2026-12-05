let allBudgets = [];
let editingBudgetId = null;

(async function () {
  const admin = requireAdmin();
  if (!admin) return;
  document.getElementById("topbarUser").textContent = admin.name;
  await loadData();
})();

async function loadData() {
  const resultArea = document.getElementById("resultArea");
  resultArea.innerHTML = UI.spinner();
  editingBudgetId = null;

  try {
    const res = await Api.get("/admin/budgets");
    allBudgets = res.data.budgets;
    renderTable();
  } catch (err) {
    resultArea.innerHTML = UI.error(err.message);
  }
}

function renderTable() {
  const resultArea = document.getElementById("resultArea");

  if (!allBudgets.length) {
    resultArea.innerHTML = UI.empty("No budgets found.");
    return;
  }

  resultArea.innerHTML = `
    <div class="table-wrapper">
      <table class="data-table">
        <thead>
          <tr>
            <th>Student</th>
            <th>Monthly Income</th>
            <th>Monthly Budget</th>
            <th>Total Expenses</th>
            <th>Remaining</th>
            <th>Utilization</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          ${allBudgets.map(rowHtml).join("")}
        </tbody>
      </table>
    </div>`;
}

function rowHtml(b) {
  const studentCell = `${escapeHtml(b.studentName)}<br /><span class="text-muted" style="font-size: 12px;">${escapeHtml(b.studentEmail)}</span>`;

  if (editingBudgetId === b.id) {
    return `<tr>
      <td>${studentCell}</td>
      <td><input type="number" class="form-control" id="editIncome" value="${b.monthlyIncome}" min="0" step="0.01" /></td>
      <td><input type="number" class="form-control" id="editBudget" value="${b.monthlyBudget}" min="0" step="0.01" /></td>
      <td>${formatCurrency(b.totalExpenses)}</td>
      <td>${remainingHtml(b.remaining)}</td>
      <td>${utilizationHtml(b.utilization)}</td>
      <td>
        <button class="btn btn-primary btn-sm" onclick="saveEdit('${b.id}')">Save</button>
        <button class="btn btn-secondary btn-sm" onclick="cancelEdit()">Cancel</button>
      </td>
    </tr>`;
  }

  return `<tr>
    <td>${studentCell}</td>
    <td>${formatCurrency(b.monthlyIncome)}</td>
    <td>${formatCurrency(b.monthlyBudget)}</td>
    <td>${formatCurrency(b.totalExpenses)}</td>
    <td>${remainingHtml(b.remaining)}</td>
    <td>${utilizationHtml(b.utilization)}</td>
    <td>
      <button class="btn btn-secondary btn-sm" onclick="startEdit('${b.id}')">Edit</button>
      <button class="btn btn-danger btn-sm" onclick="deleteBudget('${b.id}')">Delete</button>
    </td>
  </tr>`;
}

function remainingHtml(remaining) {
  const formatted = formatCurrency(remaining);
  return remaining < 0 ? `<span class="text-danger">${formatted}</span>` : formatted;
}

function utilizationHtml(utilization) {
  const text = `${utilization}%`;
  if (utilization >= 100) return `<span class="text-danger">${text}</span>`;
  if (utilization >= 80) return `<span class="text-warning">${text}</span>`;
  return text;
}

function startEdit(id) {
  editingBudgetId = id;
  renderTable();
}

function cancelEdit() {
  editingBudgetId = null;
  renderTable();
}

async function saveEdit(id) {
  const monthlyIncome = parseFloat(document.getElementById("editIncome").value);
  const monthlyBudget = parseFloat(document.getElementById("editBudget").value);
  try {
    await Api.put(`/admin/budgets/${id}`, { monthlyIncome, monthlyBudget });
    Toast.show("Budget updated successfully", "success");
    editingBudgetId = null;
    await loadData();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}

function deleteBudget(id) {
  Modal.confirm({
    title: "Delete budget?",
    message: "This action cannot be undone.",
    confirmText: "Delete",
    danger: true,
    onConfirm: async () => {
      try {
        await Api.delete(`/admin/budgets/${id}`);
        Toast.show("Budget deleted successfully", "success");
        await loadData();
      } catch (err) {
        Toast.show(err.message, "error");
      }
    },
  });
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}
