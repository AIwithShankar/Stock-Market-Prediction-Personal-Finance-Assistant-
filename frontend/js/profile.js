(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  try {
    const res = await Api.get("/auth/me");
    const u = res.data.user;
    document.getElementById("profileInfo").innerHTML = `
      <div class="category-row"><span>Name</span><strong>${u.name}</strong></div>
      <div class="category-row"><span>Email</span><strong>${u.email}</strong></div>
      <div class="category-row"><span>Role</span><strong>${u.role}</strong></div>
      <div class="category-row"><span>Status</span><strong>${Badges.status(u.status)}</strong></div>
      <div class="category-row"><span>Member Since</span><strong>${new Date(u.createdAt).toLocaleDateString()}</strong></div>
    `;
  } catch (err) {
    document.getElementById("profileInfo").innerHTML = UI.error(err.message);
  }
})();
