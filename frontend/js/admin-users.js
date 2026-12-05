let allUsers = [];
let editingUserId = null;
let searchDebounceTimer = null;

(async function () {
  const admin = requireAdmin();
  if (!admin) return;
  document.getElementById("topbarUser").textContent = admin.name;

  document.getElementById("searchInput").addEventListener("input", () => {
    clearTimeout(searchDebounceTimer);
    searchDebounceTimer = setTimeout(loadData, 300);
  });
  document.getElementById("roleFilter").addEventListener("change", loadData);
  document.getElementById("statusFilter").addEventListener("change", loadData);

  await loadData();
})();

async function loadData() {
  const resultArea = document.getElementById("resultArea");
  resultArea.innerHTML = UI.spinner();
  editingUserId = null;

  const search = document.getElementById("searchInput").value.trim();
  const role = document.getElementById("roleFilter").value;
  const status = document.getElementById("statusFilter").value;

  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (role) params.set("role", role);
  if (status) params.set("status", status);

  try {
    const res = await Api.get(`/admin/users?${params.toString()}`);
    allUsers = res.data.users;
    renderTable();
  } catch (err) {
    resultArea.innerHTML = UI.error(err.message);
  }
}

function renderTable() {
  const resultArea = document.getElementById("resultArea");

  if (!allUsers.length) {
    resultArea.innerHTML = UI.empty("No users found.");
    return;
  }

  resultArea.innerHTML = `
    <div class="table-wrapper">
      <table class="data-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Email</th>
            <th>Role</th>
            <th>Status</th>
            <th>Created</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          ${allUsers.map(rowHtml).join("")}
        </tbody>
      </table>
    </div>`;
}

function rowHtml(u) {
  const createdDate = u.createdAt ? new Date(u.createdAt).toLocaleDateString() : "-";

  if (editingUserId === u.id) {
    return `<tr>
      <td><input type="text" class="form-control" id="editName" value="${escapeAttr(u.name)}" /></td>
      <td><input type="email" class="form-control" id="editEmail" value="${escapeAttr(u.email)}" /></td>
      <td>${u.role}</td>
      <td>${Badges.status(u.status)}</td>
      <td>${createdDate}</td>
      <td>
        <button class="btn btn-primary btn-sm" onclick="saveEdit('${u.id}')">Save</button>
        <button class="btn btn-secondary btn-sm" onclick="cancelEdit()">Cancel</button>
      </td>
    </tr>`;
  }

  return `<tr>
    <td>${escapeHtml(u.name)}</td>
    <td>${escapeHtml(u.email)}</td>
    <td>${u.role}</td>
    <td>${Badges.status(u.status)}</td>
    <td>${createdDate}</td>
    <td>
      ${
        u.status === "active"
          ? `<button class="btn btn-secondary btn-sm" onclick="toggleStatus('${u.id}', 'inactive')">Deactivate</button>`
          : `<button class="btn btn-secondary btn-sm" onclick="toggleStatus('${u.id}', 'active')">Activate</button>`
      }
      ${
        u.role === "student"
          ? `<button class="btn btn-secondary btn-sm" onclick="toggleRole('${u.id}', 'admin')">Make Admin</button>`
          : `<button class="btn btn-secondary btn-sm" onclick="toggleRole('${u.id}', 'student')">Make Student</button>`
      }
      <button class="btn btn-secondary btn-sm" onclick="startEdit('${u.id}')">Edit</button>
      <button class="btn btn-danger btn-sm" onclick="deleteUser('${u.id}')">Delete</button>
    </td>
  </tr>`;
}

function startEdit(id) {
  editingUserId = id;
  renderTable();
}

function cancelEdit() {
  editingUserId = null;
  renderTable();
}

async function saveEdit(id) {
  const name = document.getElementById("editName").value.trim();
  const email = document.getElementById("editEmail").value.trim();
  try {
    await Api.put(`/admin/users/${id}`, { name, email });
    Toast.show("User updated successfully", "success");
    editingUserId = null;
    await loadData();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}

function toggleStatus(id, newStatus) {
  if (newStatus === "inactive") {
    Modal.confirm({
      title: "Deactivate user?",
      message: "This user will no longer be able to log in.",
      confirmText: "Deactivate",
      danger: true,
      onConfirm: () => doToggleStatus(id, newStatus),
    });
  } else {
    doToggleStatus(id, newStatus);
  }
}

async function doToggleStatus(id, newStatus) {
  try {
    await Api.patch(`/admin/users/${id}/status`, { status: newStatus });
    Toast.show("User status updated", "success");
    await loadData();
  } catch (err) {
    Toast.show(err.message, "error");
  }
}

function toggleRole(id, newRole) {
  Modal.confirm({
    title: newRole === "admin" ? "Grant admin access?" : "Revoke admin access?",
    message:
      newRole === "admin"
        ? "This user will gain full administrative privileges over the platform."
        : "This user will lose administrative privileges.",
    confirmText: "Confirm",
    danger: true,
    onConfirm: async () => {
      try {
        await Api.patch(`/admin/users/${id}/role`, { role: newRole });
        Toast.show("User role updated", "success");
        await loadData();
      } catch (err) {
        Toast.show(err.message, "error");
      }
    },
  });
}

function deleteUser(id) {
  Modal.confirm({
    title: "Delete user?",
    message: "This action cannot be undone.",
    confirmText: "Delete",
    danger: true,
    onConfirm: async () => {
      try {
        await Api.delete(`/admin/users/${id}`);
        Toast.show("User deleted successfully", "success");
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
