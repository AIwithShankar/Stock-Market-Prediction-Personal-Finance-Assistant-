const EXPENSE_CATEGORIES = [
  "Food",
  "Transport",
  "Education",
  "Entertainment",
  "Shopping",
  "Accommodation",
  "Subscriptions",
  "Other",
];

let allExpenses = [];
let editingExpenseId = null;

(async function () {
  const admin = requireAdmin();
  if (!admin) return;
  document.getElementById("topbarUser").textContent = admin.name;

  document.getElementById("categoryFilter").addEventListener("change", loadData);
  document.getElementById("studentSearch").addEventListener("input", renderTable);

  await loadData();
})();

async function loadData() {
  const resultArea = document.getElementById("resultArea");
  resultArea.innerHTML = UI.spinner();
  editingExpenseId = null;

  const category = document.getElementById("categoryFilter").value;
  const params = new URLSearchParams();
  if (category) params.set("category", category);

  try {
    const res = await Api.get(`/admin/expenses?${params.toString()}`);
    allExpenses = res.data.expenses;
    renderTable();
  } catch (err) {
    resultArea.innerHTML = UI.error(err.message);
  }
}

function renderTable() {
  const resultArea = document.getElementById("resultArea");
  const search = document.getElementById("studentSearch").value.trim().toLowerCase();

  const filtered = search
    ? allExpenses.filter((e) => (e.studentName || "").toLowerCase().includes(search))
    : allExpenses;

  if (!filtered.length) {
    resultArea.innerHTML = UI.empty("No expenses found.");
    return;
  }

  resultArea.innerHTML = `
    <div class="table-wrapper">
      <table class="data-table">
        <thead>
          <tr>
            <th>Student</th>
            <th>Category</th>
            <th>Description</th>
            <th>Date</th>
            <th>Amount</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          ${filtered.map(rowHtml).join("")}
        </tbody>
      </table>
    </div>`;
}

function rowHtml(e) {
  if (editingExpenseId === e.id) {
    return `<tr>
      <td>${escapeHtml(e.studentName)}</td>
      <td>
        <select class="form-control" id="editCategory">
          ${EXPENSE_CATEGORIES.map((c) => `<option value="${c}" ${c === e.category ? "selected" : ""}>${c}</option>`).join("")}
        </select>
      </td>
      <td><input type="text" class="form-control" id="editDescription" value="${escapeAttr(e.description || "")}" /></td>
      <td><input type="date" class="form-control" id="editDate" value="${e.date}" /></td>
      <td><input type="number" class="form-control" id="editAmount" value="${e.amount}" min="0" step="0.01" /></td>
      <td>
        <button class="btn btn-primary btn-sm" onclick="saveEdit('${e.id}')">Save</button>
        <button class="btn btn-secondary btn-sm" onclick="cancelEdit()">Cancel</button>
      </td>
    </tr>`;
  }

  return `<tr>
    <td>${escapeHtml(e.studentName)}</td>
    <td>${escapeHtml(e.category)}</td>
    <td>${escapeHtml(e.description || "-")}</td>
    <td>${e.date}</td>
    <td>${formatCurrency(e.amount)}</td>
    <td>
      <button class="btn btn-secondary btn-sm" onclick="startEdit('${e.id}')">Edit</button>
      <button class="btn btn-danger btn-sm" onclick="deleteExpense('${e.id}')">Delete</button>
    </td>
  </tr>`;
}

function startEdit(id) {
  editingExpenseId = id;
  renderTable();
}

function cancelEdit() {
  editingExpenseId = null;
  renderTable();
}

async function saveEdit(id) {
  const payload = {
    amount: parseFloat(document.getElementById("editAmount").value),
    category: document.getElementById("editCategory").value,
    description: document.getElementById("editDescription").value,
    date: document.getElementById("editDate").value,
  };
  try {
    await Api.put(`/admin/expenses/${id}`, payload);
    Toast.show("Expense updated successfully", "success");
    editingExpenseId = null;
    await loadData();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}

function deleteExpense(id) {
  Modal.confirm({
    title: "Delete expense?",
    message: "This action cannot be undone.",
    confirmText: "Delete",
    danger: true,
    onConfirm: async () => {
      try {
        await Api.delete(`/admin/expenses/${id}`);
        Toast.show("Expense deleted successfully", "success");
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

function escapeAttr(str) {
  return escapeHtml(str).replace(/"/g, "&quot;");
}
