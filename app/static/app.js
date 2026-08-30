const configFields = [
  "openai_api_key",
  "openai_model",
  "monday_api_token",
  "monday_api_version",
  "deals_board_id",
  "work_orders_board_id",
];

const messagesEl = document.getElementById("messages");
const formEl = document.getElementById("chatForm");
const messageInput = document.getElementById("message");
const leadershipBtn = document.getElementById("leadershipBtn");
const pulseBtn = document.getElementById("pulseBtn");
const connectionBtn = document.getElementById("connectionBtn");
const pulseCardsEl = document.getElementById("pulseCards");
const boardDetailsEl = document.getElementById("boardDetails");
const chatOpenAiKeyEl = document.getElementById("chat_openai_api_key");
const history = [];

function loadConfig() {
  configFields.forEach((field) => {
    const value = localStorage.getItem(`skylark_${field}`);
    if (value !== null) document.getElementById(field).value = value;
  });
  if (chatOpenAiKeyEl) {
    chatOpenAiKeyEl.value = document.getElementById("openai_api_key").value;
  }
}

function readConfig() {
  const config = {};
  if (chatOpenAiKeyEl && chatOpenAiKeyEl.value.trim()) {
    document.getElementById("openai_api_key").value = chatOpenAiKeyEl.value.trim();
    localStorage.setItem("skylark_openai_api_key", chatOpenAiKeyEl.value.trim());
  }
  configFields.forEach((field) => {
    const value = document.getElementById(field).value.trim();
    config[field] = value;
    localStorage.setItem(`skylark_${field}`, value);
  });
  return config;
}

function readConfigOverride() {
  const config = readConfig();
  return Object.values(config).some((value) => value) ? config : {};
}

function addMessage(role, html) {
  const div = document.createElement("div");
  div.className = `message ${role}`;
  div.innerHTML = html;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function renderInsight(payload) {
  const quality = payload.data_quality?.length
    ? `<p><strong>Data caveats:</strong> ${payload.data_quality.join(" ")}</p>`
    : "";
  const followUp = payload.follow_up_question
    ? `<p><strong>Follow-up:</strong> ${payload.follow_up_question}</p>`
    : "";
  const sql = payload.sql ? `<details><summary>SQL used</summary><pre>${payload.sql}</pre></details>` : "";
  const preview = payload.result_preview?.length
    ? `<details><summary>Result preview</summary><pre>${JSON.stringify(payload.result_preview, null, 2)}</pre></details>`
    : "";
  addMessage("assistant", `<p>${payload.answer}</p>${quality}${followUp}${sql}${preview}`);
}

function money(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value || 0);
}

function renderPulseCard(title, lines, metric = "") {
  return `
    <article class="pulse-card">
      <h3>${title}</h3>
      ${metric ? `<div class="metric">${metric}</div>` : ""}
      <p>${lines.join("<br>")}</p>
    </article>
  `;
}

function renderPulse(profile) {
  const sections = ["deals", "work_orders"];
  pulseCardsEl.innerHTML = sections.map((key) => {
    const board = profile[key];
    const semantic = Object.keys(board.semantic_map || {}).join(", ") || "No strong semantic matches yet";
    const topStatus = (board.kpis?.status_mix || []).slice(0, 3).map((row) => `${row.label}: ${row.total}`);
    const topSector = (board.kpis?.sector_mix || []).slice(0, 3).map((row) => `${row.label}: ${row.total}`);
    const caveat = (board.data_quality || [])[0] || "Coverage looks usable for exploratory analysis.";
    const metric = board.kpis?.total_revenue_like ? money(board.kpis.total_revenue_like) : `${board.row_count} rows`;
    return renderPulseCard(
      key === "deals" ? "Deals Pulse" : "Work Orders Pulse",
      [
        `Rows: ${board.row_count}`,
        `Semantic map: ${semantic}`,
        topStatus.length ? `Status mix: ${topStatus.join(" | ")}` : "Status mix unavailable",
        topSector.length ? `Sector mix: ${topSector.join(" | ")}` : "Sector mix unavailable",
        `Caveat: ${caveat}`,
      ],
      metric,
    );
  }).join("");
}

function renderBoardDetails(profile) {
  const details = profile.board_details || {};
  const sections = [
    { key: "deals", label: "Deals Board" },
    { key: "work_orders", label: "Work Orders Board" },
  ];
  boardDetailsEl.innerHTML = sections.map(({ key, label }) => {
    const board = details[key] || {};
    const boardProfile = profile[key] || {};
    const semantic = Object.entries(boardProfile.semantic_map || {})
      .slice(0, 6)
      .map(([concept, col]) => `${concept} -> ${col.title}`)
      .join("<br>");
    return `
      <article class="schema-card">
        <h3>${label}</h3>
        <p><strong>Name:</strong> ${board.board_name || "Not loaded yet"}</p>
        <p><strong>Board ID:</strong> ${board.board_id || "-"}</p>
        <p><strong>Rows detected:</strong> ${boardProfile.row_count ?? "-"}</p>
        <p><strong>Columns detected:</strong> ${board.column_count ?? "-"}</p>
        <p><strong>Live source:</strong> monday.com API</p>
        <p><strong>Detected fields:</strong><br>${semantic || "Load board pulse to inspect fields."}</p>
      </article>
    `;
  }).join("");
}

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.detail || "Request failed");
  }
  return payload;
}

function formatErrorMessage(error) {
  const message = error.message || "Request failed";
  if (message.includes("Missing configuration: OpenAI API key")) {
    return "This app instance is missing its server-side OpenAI API key. Add OPENAI_API_KEY in deployment settings, or use the Advanced Override section for local testing.";
  }
  return message;
}

async function loadPulse() {
  pulseCardsEl.innerHTML = renderPulseCard("Loading", ["Profiling live monday.com boards..."]);
  try {
    const payload = await postJson("/api/profile", readConfigOverride());
    renderPulse(payload);
    renderBoardDetails(payload);
  } catch (error) {
    pulseCardsEl.innerHTML = renderPulseCard("Profile unavailable", [error.message]);
    boardDetailsEl.innerHTML = renderPulseCard("Board details unavailable", [error.message]);
  }
}

formEl.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = messageInput.value.trim();
  if (!message) return;
  addMessage("user", `<p>${message}</p>`);
  history.push({ role: "user", content: message });
  messageInput.value = "";
  addMessage("assistant", `<p>Analyzing live monday.com data...</p>`);
  try {
    const payload = await postJson("/api/chat", {
      message,
      history,
      config: readConfigOverride(),
    });
    messagesEl.lastChild.remove();
    renderInsight(payload);
    history.push({ role: "assistant", content: payload.answer });
  } catch (error) {
    messagesEl.lastChild.remove();
    addMessage("assistant", `<p>${formatErrorMessage(error)}</p>`);
  }
});

leadershipBtn.addEventListener("click", async () => {
  addMessage("assistant", "<p>Preparing a leadership update...</p>");
  try {
    const payload = await postJson("/api/leadership-update", {
      focus: "Prepare a leadership update for founders covering pipeline health, revenue signals, execution risk, and next actions.",
      config: readConfigOverride(),
    });
    messagesEl.lastChild.remove();
    addMessage("assistant", `<pre>${payload.update}</pre>`);
  } catch (error) {
    messagesEl.lastChild.remove();
    addMessage("assistant", `<p>${formatErrorMessage(error)}</p>`);
  }
});

pulseBtn.addEventListener("click", loadPulse);
connectionBtn.addEventListener("click", async () => {
  addMessage("assistant", "<p>Testing monday.com and model connectivity...</p>");
  try {
    const payload = await postJson("/api/connection-test", readConfigOverride());
    messagesEl.lastChild.remove();
    addMessage(
      "assistant",
      `<p>Connection looks good. Deals rows detected: <strong>${payload.deals_rows}</strong>. Work orders rows detected: <strong>${payload.work_orders_rows}</strong>.</p>`,
    );
  } catch (error) {
    messagesEl.lastChild.remove();
    addMessage("assistant", `<p>${formatErrorMessage(error)}</p>`);
  }
});

document.querySelectorAll(".prompt-chip").forEach((button) => {
  button.addEventListener("click", () => {
    messageInput.value = button.textContent.trim();
    messageInput.focus();
  });
});

document.querySelectorAll(".question-chip").forEach((button) => {
  button.addEventListener("click", () => {
    const text = button.textContent.trim();
    messageInput.value = text;
    messageInput.focus();
  });
});

loadConfig();
pulseCardsEl.innerHTML = renderPulseCard("Loading", ["Connecting to live monday.com boards..."]);
boardDetailsEl.innerHTML = `
  <article class="schema-card">
    <h3>Deals Board</h3>
    <p>Loading live board details...</p>
  </article>
  <article class="schema-card">
    <h3>Work Orders Board</h3>
    <p>Loading live board details...</p>
  </article>
`;
loadPulse();
