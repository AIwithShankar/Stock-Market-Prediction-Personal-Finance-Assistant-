let allExpenses = [];

(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  document.getElementById("date").valueAsDate = new Date();
  await loadExpenses();

  document.getElementById("expenseForm").addEventListener("submit", onSubmit);
  document.getElementById("cancelEditBtn").addEventListener("click", resetForm);
})();

async function loadExpenses() {
  const tableEl = document.getElementById("expenseTableWrapper");
  const cardEl = document.getElementById("expenseCardList");
  try {
    const res = await Api.get("/expenses");
    allExpenses = res.data.expenses;

    const categorySelect = document.getElementById("category");
    if (!categorySelect.dataset.loaded) {
      categorySelect.innerHTML = res.data.categories.map((c) => `<option>${c}</option>`).join("");
      categorySelect.dataset.loaded = "true";
    }

    if (!allExpenses.length) {
      tableEl.innerHTML = UI.empty("You haven't added any expenses yet.");
      cardEl.innerHTML = "";
      return;
    }

    tableEl.innerHTML = `
      <div class="table-wrapper responsive-cards"><table class="data-table">
        <thead><tr><th>Date</th><th>Category</th><th>Description</th><th>Amount</th><th>Actions</th></tr></thead>
        <tbody>
          ${allExpenses.map(rowHtml).join("")}
        </tbody>
      </table></div>`;

    cardEl.innerHTML = allExpenses
      .map(
        (e) => `
      <div class="expense-card">
        <div class="expense-card-top"><span>${e.category}</span><span>${formatCurrency(e.amount)}</span></div>
        <div class="expense-card-meta">${e.date} ${e.description ? "· " + e.description : ""}</div>
        <div class="expense-card-actions">
          <button class="btn btn-secondary btn-sm" onclick="editExpense('${e.id}')">Edit</button>
          <button class="btn btn-danger btn-sm" onclick="deleteExpense('${e.id}')">Delete</button>
        </div>
      </div>`
      )
      .join("");
  } catch (err) {
    tableEl.innerHTML = UI.error(err.message);
  }
}

function rowHtml(e) {
  return `<tr>
    <td>${e.date}</td><td>${e.category}</td><td>${e.description || "-"}</td><td>${formatCurrency(e.amount)}</td>
    <td>
      <button class="btn btn-secondary btn-sm" onclick="editExpense('${e.id}')">Edit</button>
      <button class="btn btn-danger btn-sm" onclick="deleteExpense('${e.id}')">Delete</button>
    </td>
  </tr>`;
}

async function onSubmit(e) {
  e.preventDefault();
  const id = document.getElementById("expenseId").value;
  const payload = {
    amount: parseFloat(document.getElementById("amount").value),
    category: document.getElementById("category").value,
    date: document.getElementById("date").value,
    description: document.getElementById("description").value,
  };
  const btn = document.getElementById("saveExpenseBtn");
  btn.disabled = true;
  try {
    if (id) {
      await Api.put(`/expenses/${id}`, payload);
      Toast.show("Expense updated successfully", "success");
    } else {
      await Api.post("/expenses", payload);
      Toast.show("Expense added successfully", "success");
    }
    resetForm();
    await loadExpenses();
  } catch (err) {
    Toast.show(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

function editExpense(id) {
  const expense = allExpenses.find((e) => e.id === id);
  if (!expense) return;
  document.getElementById("expenseId").value = expense.id;
  document.getElementById("amount").value = expense.amount;
  document.getElementById("category").value = expense.category;
  document.getElementById("date").value = expense.date;
  document.getElementById("description").value = expense.description || "";
  document.getElementById("formTitle").textContent = "Edit Expense";
  document.getElementById("saveExpenseBtn").textContent = "Update Expense";
  document.getElementById("cancelEditBtn").classList.remove("hidden");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function deleteExpense(id) {
  Modal.confirm({
    title: "Delete expense?",
    message: "This action cannot be undone.",
    confirmText: "Delete",
    onConfirm: async () => {
      try {
        await Api.delete(`/expenses/${id}`);
        Toast.show("Expense deleted successfully", "success");
        await loadExpenses();
      } catch (err) {
        Toast.show(err.message, "error");
      }
    },
  });
}

function resetForm() {
  document.getElementById("expenseForm").reset();
  document.getElementById("expenseId").value = "";
  document.getElementById("date").valueAsDate = new Date();
  document.getElementById("formTitle").textContent = "Add Expense";
  document.getElementById("saveExpenseBtn").textContent = "Add Expense";
  document.getElementById("cancelEditBtn").classList.add("hidden");
}
