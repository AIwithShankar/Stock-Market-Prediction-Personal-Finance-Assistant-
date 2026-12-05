(async function () {
  const user = requireAuth();
  if (!user) return;
  initTopbarUser("topbarUser");

  addBubble("Hi! I'm your financial assistant. Ask me about your budget, savings, or whether a virtual investment might be affordable right now.", "bot");

  document.getElementById("chatForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("chatInput");
    const message = input.value.trim();
    if (!message) return;
    addBubble(message, "user");
    input.value = "";
    await sendMessage(message);
  });

  document.querySelectorAll(".suggestion-chip").forEach((chip) => {
    chip.addEventListener("click", async () => {
      const q = chip.dataset.q;
      addBubble(q, "user");
      await sendMessage(q);
    });
  });
})();

async function sendMessage(message) {
  try {
    const res = await Api.post("/assistant", { message });
    addBubble(res.data.reply, "bot");
  } catch (err) {
    addBubble("Sorry, I couldn't process that right now.", "bot");
  }
}

function addBubble(text, sender) {
  const win = document.getElementById("chatWindow");
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${sender}`;
  bubble.textContent = text;
  win.appendChild(bubble);
  win.scrollTop = win.scrollHeight;
}
