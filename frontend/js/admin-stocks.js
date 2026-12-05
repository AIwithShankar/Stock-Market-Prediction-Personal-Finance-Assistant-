let allStocks = [];
let editingRowId = null;

(async function () {
  const admin = requireAdmin();
  if (!admin) return;
  document.getElementById("topbarUser").textContent = admin.name;
  await loadData();

  document.getElementById("addStockBtn").addEventListener("click", openAddForm);
  document.getElementById("cancelStockFormBtn").addEventListener("click", closeForm);
  document.getElementById("stockForm").addEventListener("submit", onFormSubmit);
})();

async function loadData() {
  const wrapper = document.getElementById("stocksTableWrapper");
  wrapper.innerHTML = UI.spinner();
  try {
    const res = await Api.get("/admin/stocks");
    allStocks = res.data.stocks;
    renderTable();
  } catch (err) {
    wrapper.innerHTML = UI.error(err.message);
  }
}

function renderTable() {
  const wrapper = document.getElementById("stocksTableWrapper");
  if (!allStocks.length) {
    wrapper.innerHTML = UI.empty("No stocks found.");
    return;
  }
  wrapper.innerHTML = `
    <div class="table-wrapper">
      <table class="data-table">
        <thead>
          <tr>
            <th>Symbol</th><th>Company</th><th>Exchange</th><th>Sector</th><th>Industry</th><th>Status</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          ${allStocks.map(rowHtml).join("")}
        </tbody>
      </table>
    </div>`;
}

function rowHtml(s) {
  if (editingRowId === s.id) {
    return `<tr>
      <td><input type="text" class="form-control" id="edit-symbol-${s.id}" value="${escapeAttr(s.symbol)}" disabled /></td>
      <td><input type="text" class="form-control" id="edit-company-${s.id}" value="${escapeAttr(s.company)}" /></td>
      <td><input type="text" class="form-control" id="edit-exchange-${s.id}" value="${escapeAttr(s.exchange)}" /></td>
      <td><input type="text" class="form-control" id="edit-sector-${s.id}" value="${escapeAttr(s.sector || "")}" /></td>
      <td><input type="text" class="form-control" id="edit-industry-${s.id}" value="${escapeAttr(s.industry || "")}" /></td>
      <td>
        <select class="form-control" id="edit-status-${s.id}">
          <option value="active" ${s.status === "active" ? "selected" : ""}>Active</option>
          <option value="inactive" ${s.status === "inactive" ? "selected" : ""}>Inactive</option>
        </select>
      </td>
      <td>
        <button class="btn btn-primary btn-sm" onclick="saveRowEdit('${s.id}')">Save</button>
        <button class="btn btn-secondary btn-sm" onclick="cancelRowEdit()">Cancel</button>
      </td>
    </tr>`;
  }

  return `<tr>
    <td>${s.symbol}</td>
    <td>${s.company}</td>
    <td>${s.exchange}</td>
    <td>${s.sector || "-"}</td>
    <td>${s.industry || "-"}</td>
    <td>${Badges.status(s.status)}</td>
    <td>
      <button class="btn btn-secondary btn-sm" onclick="startRowEdit('${s.id}')">Edit</button>
      <button class="btn btn-secondary btn-sm" onclick="toggleStatus('${s.id}')">${s.status === "active" ? "Disable" : "Enable"}</button>
      <button class="btn btn-danger btn-sm" onclick="deleteStock('${s.id}')">Delete</button>
    </td>
  </tr>`;
}

function escapeAttr(value) {
  return String(value).replace(/&/g, "&amp;").replace(/"/g, "&quot;");
}

function startRowEdit(id) {
  editingRowId = id;
  renderTable();
}

function cancelRowEdit() {
  editingRowId = null;
  renderTable();
}

async function saveRowEdit(id) {
  const payload = {
    company: document.getElementById(`edit-company-${id}`).value.trim(),
    exchange: document.getElementById(`edit-exchange-${id}`).value.trim(),
    sector: document.getElementById(`edit-sector-${id}`).value.trim(),
    industry: document.getElementById(`edit-industry-${id}`).value.trim(),
    status: document.getElementById(`edit-status-${id}`).value,
  };
  try {
    await Api.put(`/admin/stocks/${id}`, payload);
    Toast.show("Stock updated successfully", "success");
    editingRowId = null;
    await loadData();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}

async function toggleStatus(id) {
  const stock = allStocks.find((s) => s.id === id);
  if (!stock) return;
  const newStatus = stock.status === "active" ? "inactive" : "active";
  try {
    await Api.put(`/admin/stocks/${id}`, { status: newStatus });
    Toast.show(`Stock ${newStatus === "active" ? "enabled" : "disabled"} successfully`, "success");
    await loadData();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}

function deleteStock(id) {
  const stock = allStocks.find((s) => s.id === id);
  Modal.confirm({
    title: "Delete stock?",
    message: `This will permanently delete ${stock ? stock.symbol : "this stock"}. This action cannot be undone.`,
    confirmText: "Delete",
    danger: true,
    onConfirm: async () => {
      try {
        await Api.delete(`/admin/stocks/${id}`);
        Toast.show("Stock deleted successfully", "success");
        await loadData();
      } catch (err) {
        Toast.show(err.message, "error");
      }
    },
  });
}

function openAddForm() {
  document.getElementById("stockForm").reset();
  document.getElementById("stockId").value = "";
  document.getElementById("stockFormTitle").textContent = "Add Stock";
  document.getElementById("saveStockBtn").textContent = "Add Stock";
  document.getElementById("symbol").disabled = false;
  document.getElementById("stockFormCard").classList.remove("hidden");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function closeForm() {
  document.getElementById("stockFormCard").classList.add("hidden");
  document.getElementById("stockForm").reset();
}

async function onFormSubmit(e) {
  e.preventDefault();
  const payload = {
    symbol: document.getElementById("symbol").value.trim().toUpperCase(),
    company: document.getElementById("company").value.trim(),
    exchange: document.getElementById("exchange").value.trim(),
    sector: document.getElementById("sector").value.trim(),
    industry: document.getElementById("industry").value.trim(),
    status: document.getElementById("status").value,
  };
  const btn = document.getElementById("saveStockBtn");
  btn.disabled = true;
  try {
    await Api.post("/admin/stocks", payload);
    Toast.show("Stock added successfully", "success");
    closeForm();
    await loadData();
  } catch (err) {
    Toast.show(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}
