(async function () {
  const admin = requireAdmin();
  if (!admin) return;
  document.getElementById("topbarUser").textContent = admin.name;

  const body = document.getElementById("settingsBody");
  body.innerHTML = UI.spinner();

  try {
    const res = await Api.get("/admin/settings");
    renderForm(res.data.settings);
  } catch (err) {
    body.innerHTML = UI.error(err.message);
  }
})();

function renderForm(settings) {
  const body = document.getElementById("settingsBody");
  body.innerHTML = `
    <form id="settingsForm">
      <div class="settings-section">
        <h3>General</h3>
        <div class="form-group">
          <label for="appName">App Name</label>
          <input type="text" id="appName" class="form-control" value="${settings.appName}" required />
        </div>
      </div>

      <div class="settings-section">
        <h3>Feature Toggles</h3>
        <div class="form-group">
          <label><input type="checkbox" id="registrationEnabled" ${settings.registrationEnabled ? "checked" : ""} /> Registration Enabled</label>
        </div>
        <div class="form-group">
          <label><input type="checkbox" id="predictionEnabled" ${settings.predictionEnabled ? "checked" : ""} /> Prediction Enabled</label>
        </div>
        <div class="form-group">
          <label><input type="checkbox" id="demoMode" ${settings.demoMode ? "checked" : ""} /> Demo Mode</label>
        </div>
        <div class="form-group">
          <label><input type="checkbox" id="maintenanceMode" ${settings.maintenanceMode ? "checked" : ""} /> Maintenance Mode</label>
        </div>
        <div id="maintenanceNote"></div>
      </div>

      <div class="settings-section">
        <h3>Thresholds</h3>
        <div class="form-row">
          <div class="form-group">
            <label for="budgetWarningThreshold">Budget Warning Threshold (%)</label>
            <input type="number" id="budgetWarningThreshold" class="form-control" min="0" max="100" value="${settings.budgetWarningThreshold}" required />
          </div>
          <div class="form-group">
            <label for="portfolioConcentrationThreshold">Portfolio Concentration Threshold (%)</label>
            <input type="number" id="portfolioConcentrationThreshold" class="form-control" min="0" max="100" value="${settings.portfolioConcentrationThreshold}" required />
          </div>
          <div class="form-group">
            <label for="affordabilityThreshold">Affordability Threshold (%)</label>
            <input type="number" id="affordabilityThreshold" class="form-control" min="0" max="100" value="${settings.affordabilityThreshold}" required />
          </div>
        </div>
        <div class="form-hint">Risk thresholds (LOW/MODERATE/HIGH) are managed on the Risk Settings page.</div>
      </div>

      <button type="submit" id="saveSettingsBtn" class="btn btn-primary">Save Settings</button>
    </form>
  `;

  const maintenanceCheckbox = document.getElementById("maintenanceMode");
  const maintenanceNote = document.getElementById("maintenanceNote");
  const renderMaintenanceNote = () => {
    maintenanceNote.innerHTML = maintenanceCheckbox.checked
      ? `<div class="alert alert-warning">Students will see a maintenance message. Admin panel remains accessible.</div>`
      : "";
  };
  renderMaintenanceNote();
  maintenanceCheckbox.addEventListener("change", renderMaintenanceNote);

  document.getElementById("settingsForm").addEventListener("submit", handleSubmit);
}

async function handleSubmit(e) {
  e.preventDefault();
  const btn = document.getElementById("saveSettingsBtn");
  btn.disabled = true;
  const originalText = btn.textContent;
  btn.textContent = "Saving...";

  const payload = {
    appName: document.getElementById("appName").value.trim(),
    registrationEnabled: document.getElementById("registrationEnabled").checked,
    predictionEnabled: document.getElementById("predictionEnabled").checked,
    demoMode: document.getElementById("demoMode").checked,
    maintenanceMode: document.getElementById("maintenanceMode").checked,
    budgetWarningThreshold: Number(document.getElementById("budgetWarningThreshold").value),
    portfolioConcentrationThreshold: Number(document.getElementById("portfolioConcentrationThreshold").value),
    affordabilityThreshold: Number(document.getElementById("affordabilityThreshold").value),
  };

  try {
    const res = await Api.put("/admin/settings", payload);
    renderForm(res.data.settings);
    Toast.show("Settings updated successfully", "success");
  } catch (err) {
    Toast.show(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
}
