(async function () {
  const admin = requireAdmin();
  if (!admin) return;
  document.getElementById("topbarUser").textContent = admin.name;

  document.getElementById("retrainBtn").addEventListener("click", retrainModel);

  await loadModel();
})();

async function loadModel() {
  const body = document.getElementById("modelBody");
  body.innerHTML = UI.spinner();
  try {
    const res = await Api.get("/admin/model");
    renderModel(res.data.model);
  } catch (err) {
    body.innerHTML = UI.error(err.message);
  }
}

function renderModel(model) {
  const body = document.getElementById("modelBody");
  if (!model) {
    body.innerHTML = UI.empty("No trained model found yet. Click Retrain Model to train one.", "🤖");
    return;
  }

  const trainingDate = model.trainingDate ? new Date(model.trainingDate).toLocaleString() : "N/A";
  const features = (model.features || []).map((f) => `<span class="badge badge-muted">${f}</span>`).join(" ");

  body.innerHTML = `
    <div class="card-grid">
      <div class="stat-card">
        <div class="stat-label">Model Type</div>
        <div class="stat-value" style="font-size: 16px;">${model.modelType}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Version</div>
        <div class="stat-value" style="font-size: 16px;">${model.version}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Training Date</div>
        <div class="stat-value" style="font-size: 16px;">${trainingDate}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Horizon</div>
        <div class="stat-value" style="font-size: 16px;">${model.horizonDays} days</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Samples (Train/Test)</div>
        <div class="stat-value" style="font-size: 16px;">${model.samples} (${model.trainSamples} / ${model.testSamples})</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">MAE</div>
        <div class="stat-value" style="font-size: 16px;">${model.mae}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">RMSE</div>
        <div class="stat-value" style="font-size: 16px;">${model.rmse}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">R²</div>
        <div class="stat-value" style="font-size: 16px;">${model.r2}</div>
      </div>
    </div>

    <div class="section-title" style="font-size: 15px; margin-top: 16px;">Features</div>
    <div class="chip-group">${features}</div>
  `;
}

async function retrainModel() {
  const btn = document.getElementById("retrainBtn");
  btn.disabled = true;
  const originalText = btn.textContent;
  btn.textContent = "Training model...";

  try {
    const res = await Api.post("/admin/model/train");
    renderModel(res.data.model);
    Toast.show("Model retrained successfully.", "success");
  } catch (err) {
    Toast.show(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
}
