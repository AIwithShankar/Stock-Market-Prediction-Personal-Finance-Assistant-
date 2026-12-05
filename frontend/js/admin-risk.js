(async function () {
  const admin = requireAdmin();
  if (!admin) return;
  document.getElementById("topbarUser").textContent = admin.name;

  const body = document.getElementById("riskBody");
  body.innerHTML = UI.spinner();

  try {
    const res = await Api.get("/admin/settings");
    const thresholds = res.data.settings.riskThresholds || { low: 25, moderate: 50, high: 75 };
    renderForm(thresholds);
  } catch (err) {
    body.innerHTML = UI.error(err.message);
  }
})();

function renderForm(thresholds) {
  const body = document.getElementById("riskBody");
  body.innerHTML = `
    <form id="riskForm">
      <div class="form-row">
        <div class="form-group">
          <label for="riskLow">Low Threshold</label>
          <input type="number" id="riskLow" class="form-control" min="0" max="100" value="${thresholds.low}" required />
          <div class="form-error" id="riskLowError"></div>
        </div>
        <div class="form-group">
          <label for="riskModerate">Moderate Threshold</label>
          <input type="number" id="riskModerate" class="form-control" min="0" max="100" value="${thresholds.moderate}" required />
          <div class="form-error" id="riskModerateError"></div>
        </div>
        <div class="form-group">
          <label for="riskHigh">High Threshold</label>
          <input type="number" id="riskHigh" class="form-control" min="0" max="100" value="${thresholds.high}" required />
          <div class="form-error" id="riskHighError"></div>
        </div>
      </div>

      <div class="alert alert-info" id="riskDescription"></div>

      <button type="submit" id="saveRiskBtn" class="btn btn-primary">Save Risk Thresholds</button>
    </form>
  `;

  const lowInput = document.getElementById("riskLow");
  const moderateInput = document.getElementById("riskModerate");
  const highInput = document.getElementById("riskHigh");

  const updateDescription = () => {
    const low = Number(lowInput.value);
    const moderate = Number(moderateInput.value);
    const high = Number(highInput.value);
    document.getElementById("riskDescription").innerHTML = `
      <div>Risk Score 0-${low}: <strong>LOW</strong></div>
      <div>Risk Score ${low + 1}-${moderate}: <strong>MODERATE</strong></div>
      <div>Risk Score ${moderate + 1}-${high}: <strong>HIGH</strong></div>
      <div>Risk Score ${high + 1}-100: <strong>VERY HIGH</strong></div>
    `;
  };
  updateDescription();

  [lowInput, moderateInput, highInput].forEach((input) => {
    input.addEventListener("input", updateDescription);
  });

  document.getElementById("riskForm").addEventListener("submit", handleSubmit);
}

function clearErrors() {
  document.getElementById("riskLowError").textContent = "";
  document.getElementById("riskModerateError").textContent = "";
  document.getElementById("riskHighError").textContent = "";
}

function validate(low, moderate, high) {
  clearErrors();
  let valid = true;

  [
    ["riskLowError", low, "Low"],
    ["riskModerateError", moderate, "Moderate"],
    ["riskHighError", high, "High"],
  ].forEach(([elId, value, label]) => {
    if (Number.isNaN(value) || value < 0 || value > 100) {
      document.getElementById(elId).textContent = `${label} threshold must be between 0 and 100.`;
      valid = false;
    }
  });

  if (valid && !(low < moderate && moderate < high)) {
    document.getElementById("riskModerateError").textContent = "Thresholds must satisfy Low < Moderate < High.";
    valid = false;
  }

  return valid;
}

async function handleSubmit(e) {
  e.preventDefault();
  const low = Number(document.getElementById("riskLow").value);
  const moderate = Number(document.getElementById("riskModerate").value);
  const high = Number(document.getElementById("riskHigh").value);

  if (!validate(low, moderate, high)) return;

  const btn = document.getElementById("saveRiskBtn");
  btn.disabled = true;
  const originalText = btn.textContent;
  btn.textContent = "Saving...";

  try {
    await Api.put("/admin/settings", { riskThresholds: { low, moderate, high } });
    Toast.show("Risk thresholds updated successfully", "success");
  } catch (err) {
    Toast.show(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
}
