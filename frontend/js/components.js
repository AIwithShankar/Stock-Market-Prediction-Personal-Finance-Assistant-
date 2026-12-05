/**
 * Reusable UI components: toasts, modals, badges, loading/empty/error states,
 * and mobile sidebar navigation wiring.
 */

const Toast = {
  show(message, type = "info") {
    let container = document.getElementById("toast-container");
    if (!container) {
      container = document.createElement("div");
      container.id = "toast-container";
      document.body.appendChild(container);
    }
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
  },
};
window.Toast = Toast;

const Modal = {
  confirm({ title = "Are you sure?", message = "", confirmText = "Confirm", danger = true, onConfirm }) {
    const overlay = document.createElement("div");
    overlay.className = "modal-overlay";
    overlay.innerHTML = `
      <div class="modal-box">
        <h3>${title}</h3>
        <p style="color: var(--muted); font-size: 14px;">${message}</p>
        <div class="modal-actions">
          <button class="btn btn-secondary" data-action="cancel">Cancel</button>
          <button class="btn ${danger ? "btn-danger" : "btn-primary"}" data-action="confirm">${confirmText}</button>
        </div>
      </div>`;
    document.body.appendChild(overlay);

    overlay.addEventListener("click", (e) => {
      if (e.target === overlay || e.target.dataset.action === "cancel") {
        overlay.remove();
      }
      if (e.target.dataset.action === "confirm") {
        overlay.remove();
        if (onConfirm) onConfirm();
      }
    });
  },
};
window.Modal = Modal;

const UI = {
  spinner() {
    return `<div class="loading-state"><div class="spinner"></div><p>Loading...</p></div>`;
  },
  empty(message, icon = "📭") {
    return `<div class="empty-state"><div class="icon">${icon}</div><p>${message}</p></div>`;
  },
  error(message = "Something went wrong. Please try again.") {
    return `<div class="error-state"><div class="icon">⚠️</div><p>${message}</p></div>`;
  },
};
window.UI = UI;

const Badges = {
  risk(level) {
    const map = {
      LOW: "badge-success", MODERATE: "badge-warning",
      HIGH: "badge-danger", "VERY HIGH": "badge-danger",
    };
    const cls = map[level] || "badge-muted";
    return `<span class="badge ${cls}">${level || "N/A"}</span>`;
  },
  dataSource(source) {
    const map = {
      LIVE: { cls: "badge-success", icon: "🟢", label: "LIVE DATA" },
      CACHED: { cls: "badge-warning", icon: "🟡", label: "CACHED DATA" },
      DEMO: { cls: "badge-info", icon: "🔵", label: "DEMO DATA" },
      UNAVAILABLE: { cls: "badge-muted", icon: "⚪", label: "DATA UNAVAILABLE" },
    };
    const s = map[source] || map.UNAVAILABLE;
    return `<span class="badge ${s.cls}">${s.icon} ${s.label}</span>`;
  },
  marketStatus(status) {
    const map = {
      OPEN: { cls: "badge-success", label: "🟢 MARKET OPEN" },
      CLOSED: { cls: "badge-danger", label: "🔴 MARKET CLOSED" },
      PRE_MARKET: { cls: "badge-warning", label: "🟡 PRE-MARKET" },
      AFTER_MARKET: { cls: "badge-warning", label: "🟡 AFTER-MARKET" },
    };
    const s = map[status] || { cls: "badge-muted", label: "⚪ DATA UNAVAILABLE" };
    return `<span class="badge ${s.cls}">${s.label}</span>`;
  },
  status(status) {
    return status === "active"
      ? `<span class="badge badge-success"><span class="status-dot active"></span>Active</span>`
      : `<span class="badge badge-muted"><span class="status-dot inactive"></span>Inactive</span>`;
  },
  direction(direction) {
    const cls = direction === "BULLISH" ? "bullish" : direction === "BEARISH" ? "bearish" : "neutral";
    const icon = direction === "BULLISH" ? "📈" : direction === "BEARISH" ? "📉" : "➖";
    return `<span class="direction-pill ${cls}">${icon} ${direction}</span>`;
  },
};
window.Badges = Badges;

function formatCurrency(amount) {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "N/A";
  return "₹" + Number(amount).toLocaleString("en-IN", { maximumFractionDigits: 2 });
}
window.formatCurrency = formatCurrency;

function formatChange(change, changePercent) {
  if (change === null || change === undefined) return "N/A";
  const sign = change >= 0 ? "+" : "";
  const cls = change >= 0 ? "text-success" : "text-danger";
  return `<span class="${cls}">${sign}${formatCurrency(change)} (${sign}${changePercent}%)</span>`;
}
window.formatChange = formatChange;

function setupMobileNav() {
  const btn = document.getElementById("hamburgerBtn");
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebarOverlay");
  if (!btn || !sidebar) return;

  const toggle = () => {
    sidebar.classList.toggle("open");
    if (overlay) overlay.classList.toggle("open");
  };
  btn.addEventListener("click", toggle);
  if (overlay) overlay.addEventListener("click", toggle);
}
window.setupMobileNav = setupMobileNav;

function highlightActiveNav() {
  const current = window.location.pathname.split("/").pop() || "index.html";
  document.querySelectorAll(".sidebar-nav a").forEach((a) => {
    if (a.getAttribute("href") === current) a.classList.add("active");
  });
}
window.highlightActiveNav = highlightActiveNav;

document.addEventListener("DOMContentLoaded", () => {
  setupMobileNav();
  highlightActiveNav();
});
