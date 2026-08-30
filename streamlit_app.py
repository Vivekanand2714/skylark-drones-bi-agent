from __future__ import annotations

import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from app.config import get_settings
from app.models import RuntimeConfig
from app.services.bi_agent import BIAgent
from app.services.warehouse import WarehouseManager

load_dotenv(Path(__file__).resolve().parent / ".env")

st.set_page_config(
    page_title="Skylark Drones – Monday Command Room",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Global CSS matching the FastAPI app exactly ──────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Georgia&display=swap');

:root {
  --bg: #f2ecdf;
  --panel: rgba(255,251,245,0.86);
  --ink: #1f2a36;
  --muted: #68707f;
  --accent: #0d6b57;
  --accent-2: #c56b12;
  --accent-3: #19324a;
  --line: rgba(31,42,54,0.11);
  --shadow: 0 26px 80px rgba(46,30,12,0.12);
}

html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
  background:
    radial-gradient(circle at 0% 0%, rgba(197,107,18,0.22), transparent 25%),
    radial-gradient(circle at 100% 10%, rgba(13,107,87,0.18), transparent 22%),
    radial-gradient(circle at 100% 100%, rgba(25,50,74,0.12), transparent 24%),
    linear-gradient(180deg, #fff9f2 0%, #f2ecdf 100%) !important;
  font-family: Georgia, "Times New Roman", serif !important;
  color: var(--ink) !important;
}

[data-testid="stHeader"] { background: transparent !important; }
[data-testid="block-container"] { padding-top: 2rem !important; max-width: 1120px !important; }

/* hide streamlit branding */
#MainMenu, footer, header { visibility: hidden; }

.panel {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 24px;
  box-shadow: var(--shadow);
  backdrop-filter: blur(14px);
  padding: 24px 28px;
  margin-bottom: 20px;
}

.hero {
  background: linear-gradient(135deg, rgba(255,250,243,0.94), rgba(255,255,255,0.72));
  border: 1px solid var(--line);
  border-radius: 28px;
  box-shadow: var(--shadow);
  padding: 32px;
}

.eyebrow {
  text-transform: uppercase;
  letter-spacing: 0.2em;
  color: var(--accent);
  font-size: 0.8rem;
  margin-bottom: 8px;
}

.hero h1 {
  font-size: clamp(2.2rem, 5vw, 4rem);
  line-height: 0.95;
  font-weight: 700;
  margin: 0 0 16px 0;
  color: var(--ink);
}

.hero .lede {
  color: var(--muted);
  margin: 0 0 20px 0;
  line-height: 1.5;
}

.mission-card {
  background: linear-gradient(135deg, rgba(255,250,243,0.94), rgba(255,255,255,0.72));
  border: 1px solid var(--line);
  border-radius: 28px;
  box-shadow: var(--shadow);
  padding: 28px;
  height: 100%;
}

.mission-card h2 { margin-top: 0; }
.mission-card ul { color: var(--muted); padding-left: 20px; line-height: 1.8; }

.chip-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 4px; }

.prompt-chip {
  background: rgba(25,50,74,0.06);
  color: var(--accent-3);
  border: 1px solid rgba(25,50,74,0.08);
  border-radius: 999px;
  padding: 10px 16px;
  cursor: pointer;
  font-family: Georgia, serif;
  font-size: 0.9rem;
}

.question-chip {
  background: rgba(13,107,87,0.08);
  color: var(--accent-3);
  border: 1px solid rgba(13,107,87,0.14);
  border-radius: 999px;
  padding: 10px 16px;
  cursor: pointer;
  font-family: Georgia, serif;
  font-size: 0.9rem;
}

.section-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin-bottom: 16px; }
.section-head h2 { margin: 0; }
.hint { color: var(--muted); font-size: 0.9rem; margin: 0; }

.pulse-card {
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 18px;
  background: rgba(255,255,255,0.72);
  margin-bottom: 4px;
}
.pulse-card h3 { margin: 0 0 4px 0; font-size: 1rem; color: var(--muted); font-weight: 600; }
.pulse-card .metric { font-size: 2rem; color: var(--accent); font-weight: 700; margin: 6px 0; }
.pulse-card p { margin: 4px 0; color: var(--muted); font-size: 0.88rem; line-height: 1.5; }

.schema-card {
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 20px;
  background: linear-gradient(180deg, rgba(255,255,255,0.82), rgba(248,243,236,0.82));
}
.schema-card h3 { margin-top: 0; }
.schema-card p { margin: 6px 0; color: var(--muted); font-size: 0.9rem; }

.board-card {
  border: 1px solid var(--line);
  border-radius: 20px;
  padding: 20px;
  background: linear-gradient(180deg, rgba(255,255,255,0.82), rgba(248,243,236,0.82));
}
.board-card h3 { margin-top: 0; }
.board-card p { margin: 5px 0; color: var(--muted); font-size: 0.9rem; }
.board-card strong { color: var(--ink); }

.connection-note {
  margin-top: 16px;
  padding: 14px 16px;
  border-radius: 18px;
  border: 1px solid var(--line);
  background: rgba(13,107,87,0.05);
  color: var(--muted);
  font-size: 0.88rem;
  line-height: 1.6;
}

.chat-note {
  padding: 12px 16px;
  border-radius: 16px;
  background: rgba(25,50,74,0.05);
  border: 1px solid rgba(25,50,74,0.08);
  color: var(--muted);
  font-size: 0.88rem;
  margin-bottom: 12px;
}

.answer-box {
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 18px 20px;
  background: rgba(255,255,255,0.8);
  margin-top: 12px;
}

.answer-box.user {
  background: rgba(11,110,79,0.08);
}

.caveat-box {
  padding: 10px 14px;
  border-radius: 14px;
  background: rgba(197,107,18,0.08);
  border: 1px solid rgba(197,107,18,0.2);
  color: var(--accent-2);
  font-size: 0.88rem;
  margin-top: 8px;
}

/* Override Streamlit button styles */
div[data-testid="stButton"] > button {
  background: var(--ink) !important;
  color: white !important;
  border: none !important;
  border-radius: 999px !important;
  padding: 10px 22px !important;
  font-family: Georgia, serif !important;
  font-size: 0.95rem !important;
  cursor: pointer !important;
  width: 100% !important;
}

div[data-testid="stButton"].ghost > button {
  background: transparent !important;
  color: var(--ink) !important;
  border: 1px solid var(--line) !important;
}

div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea,
div[data-testid="stPasswordInput"] input {
  background: rgba(255,255,255,0.9) !important;
  border: 1px solid var(--line) !important;
  border-radius: 14px !important;
  font-family: Georgia, serif !important;
}

div[data-testid="stExpander"] {
  border: 1px solid var(--line) !important;
  border-radius: 14px !important;
  background: rgba(255,255,255,0.6) !important;
}
</style>
""", unsafe_allow_html=True)

# ── State init ────────────────────────────────────────────────────────────────
settings = get_settings()
warehouse = WarehouseManager(cache_ttl_seconds=settings.cache_ttl_seconds)

for k, v in {
    "openai_api_key": settings.openai_api_key,
    "openai_model": settings.openai_model or "gpt-4o-mini",
    "monday_api_token": settings.monday_api_token,
    "monday_api_version": settings.monday_api_version or "2026-04",
    "deals_board_id": settings.monday_deals_board_id,
    "work_orders_board_id": settings.monday_work_orders_board_id,
    "chat_history": [],
    "prompt": "",
    "pulse_loaded": False,
    "bundle": None,
    "pulse_error": "",
}.items():
    if k not in st.session_state:
        st.session_state[k] = v


def get_runtime() -> RuntimeConfig:
    return RuntimeConfig(
        openai_api_key=st.session_state.openai_api_key,
        openai_model=st.session_state.openai_model,
        monday_api_token=st.session_state.monday_api_token,
        monday_api_version=st.session_state.monday_api_version,
        deals_board_id=st.session_state.deals_board_id,
        work_orders_board_id=st.session_state.work_orders_board_id,
    )


def money(value: float) -> str:
    try:
        return f"${value:,.0f}"
    except Exception:
        return str(value)


def load_pulse():
    cfg = get_runtime()
    if not cfg.monday_api_token or not cfg.deals_board_id or not cfg.work_orders_board_id:
        st.session_state.pulse_error = "Add monday.com credentials in the Advanced Override panel below."
        return
    try:
        bundle = warehouse.get_bundle(cfg)
        st.session_state.bundle = bundle
        st.session_state.pulse_loaded = True
        st.session_state.pulse_error = ""
    except Exception as e:
        st.session_state.pulse_error = str(e)
        st.session_state.pulse_loaded = False


# ── AUTO LOAD on first run if credentials exist ───────────────────────────────
if not st.session_state.pulse_loaded and not st.session_state.pulse_error:
    load_pulse()

# ═══════════════════════════════════════════════════════════════════
# HERO SECTION
# ═══════════════════════════════════════════════════════════════════
col_hero, col_mission = st.columns([1.7, 1], gap="medium")

with col_hero:
    st.markdown("""
    <div class="hero">
      <p class="eyebrow">Skylark Drones</p>
      <h1>The Monday Command Room.</h1>
      <p class="lede">A founder-facing BI agent that turns messy monday.com boards into pipeline intelligence,
      execution signals, and leadership-ready updates.</p>
    </div>
    """, unsafe_allow_html=True)

    # Action buttons
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("Load Board Pulse", key="pulse_btn"):
            load_pulse()
            st.rerun()
    with b2:
        if st.button("Test Connection", key="conn_btn"):
            st.session_state["run_connection_test"] = True
    with b3:
        if st.button("Create Leadership Update", key="lead_btn"):
            st.session_state["run_leadership"] = True

    # Prompt chips
    st.markdown('<div class="chip-row">', unsafe_allow_html=True)
    pc1, pc2, pc3 = st.columns(3)
    chips = [
        "How's our pipeline looking for energy sector this quarter?",
        "What revenue is at risk from slipping deals?",
        "Where do operations and sales look misaligned?",
    ]
    for col, chip in zip([pc1, pc2, pc3], chips):
        with col:
            if st.button(chip, key=f"chip_{chip[:20]}"):
                st.session_state.prompt = chip
    st.markdown('</div>', unsafe_allow_html=True)

with col_mission:
    st.markdown("""
    <div class="mission-card">
      <h2>What makes this useful</h2>
      <ul>
        <li>Reads live monday.com boards</li>
        <li>Normalizes messy fields into analyst-friendly tables</li>
        <li>Shows KPI pulse, caveats, SQL, and executive summaries</li>
      </ul>
    </div>
    """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
# BOARD PULSE + ADVANCED OVERRIDE
# ═══════════════════════════════════════════════════════════════════
col_pulse, col_override = st.columns([0.9, 1.1], gap="medium")

with col_pulse:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("""
    <div class="section-head">
      <h2>Board Pulse</h2>
      <p class="hint">Live overview of your connected boards.</p>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.pulse_error:
        st.info(st.session_state.pulse_error)
    elif st.session_state.pulse_loaded and st.session_state.bundle:
        bundle = st.session_state.bundle
        for key, label in [("deals", "Deals Pulse"), ("work_orders", "Work Orders Pulse")]:
            board = bundle.profiles[key]
            semantic = ", ".join(board.get("semantic_map", {}).keys()) or "No strong matches yet"
            top_status = board.get("kpis", {}).get("status_mix", [])[:3]
            top_sector = board.get("kpis", {}).get("sector_mix", [])[:3]
            status_str = " | ".join(f"{r['label']}: {r['total']}" for r in top_status) or "Unavailable"
            sector_str = " | ".join(f"{r['label']}: {r['total']}" for r in top_sector) or "Unavailable"
            caveat = (board.get("data_quality") or ["Coverage looks usable for exploratory analysis."])[0]
            rev = board.get("kpis", {}).get("total_revenue_like")
            metric = money(rev) if rev else f"{board['row_count']} rows"
            st.markdown(f"""
            <div class="pulse-card">
              <h3>{label}</h3>
              <div class="metric">{metric}</div>
              <p>Rows: {board['row_count']}</p>
              <p>Semantic map: {semantic}</p>
              <p>Status mix: {status_str}</p>
              <p>Sector mix: {sector_str}</p>
              <p>Caveat: {caveat}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="pulse-card">
          <h3>Loading</h3>
          <p>Connecting to live monday.com boards...</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

with col_override:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("""
    <div class="section-head">
      <h2>Advanced Override</h2>
      <p class="hint">Admin-only fallback for testing a different workspace or model key.</p>
    </div>
    """, unsafe_allow_html=True)

    oc1, oc2 = st.columns(2)
    with oc1:
        st.text_input("OpenAI API Key", key="openai_api_key", type="password")
    with oc2:
        st.text_input("OpenAI Model", key="openai_model")
    oc3, oc4 = st.columns(2)
    with oc3:
        st.text_input("monday API Token", key="monday_api_token", type="password")
    with oc4:
        st.text_input("monday API Version", key="monday_api_version")
    oc5, oc6 = st.columns(2)
    with oc5:
        st.text_input("Deals Board ID", key="deals_board_id")
    with oc6:
        st.text_input("Work Orders Board ID", key="work_orders_board_id")

    st.markdown("""
    <div class="connection-note">
      The default demo uses server-side credentials so visitors can ask questions without entering keys.<br>
      Use these fields only for local testing or to override the default workspace and model configuration.
    </div>
    """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
# CONNECTED BOARD DETAILS
# ═══════════════════════════════════════════════════════════════════
st.markdown('<div class="panel">', unsafe_allow_html=True)
st.markdown("""
<div class="section-head">
  <h2>Connected Board Details</h2>
  <p class="hint">Live board identity, row counts, and detected business fields.</p>
</div>
""", unsafe_allow_html=True)

bd1, bd2 = st.columns(2)
cols_bd = [bd1, bd2]
board_keys = [("deals", "Deals Board"), ("work_orders", "Work Orders Board")]
for col, (key, label) in zip(cols_bd, board_keys):
    with col:
        if st.session_state.pulse_loaded and st.session_state.bundle:
            bundle = st.session_state.bundle
            details = bundle.profiles.get("board_details", {}).get(key, {})
            board_profile = bundle.profiles.get(key, {})
            semantic_lines = "<br>".join(
                f"{concept} -> {col_info['title']}"
                for concept, col_info in list(board_profile.get("semantic_map", {}).items())[:6]
            ) or "Load board pulse to inspect fields."
            st.markdown(f"""
            <div class="board-card">
              <h3>{label}</h3>
              <p><strong>Name:</strong> {details.get('board_name', 'Not loaded yet')}</p>
              <p><strong>Board ID:</strong> {details.get('board_id', '-')}</p>
              <p><strong>Rows detected:</strong> {board_profile.get('row_count', '-')}</p>
              <p><strong>Columns detected:</strong> {details.get('column_count', '-')}</p>
              <p><strong>Live source:</strong> monday.com API</p>
              <p><strong>Detected fields:</strong><br>{semantic_lines}</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="board-card">
              <h3>{label}</h3>
              <p>Loading live board details...</p>
            </div>
            """, unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
# SUGGESTED BOARD DESIGN
# ═══════════════════════════════════════════════════════════════════
st.markdown('<div class="panel">', unsafe_allow_html=True)
st.markdown("""
<div class="section-head">
  <h2>Suggested monday Board Design</h2>
  <p class="hint">Aligned to the provided sample PDFs.</p>
</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px;">
  <div class="schema-card">
    <h3>Deals Board</h3>
    <p>`Deal Name` as item name</p>
    <p>`Owner code` - text or people proxy</p>
    <p>`Client Code` - text</p>
    <p>`Deal Status` - status</p>
    <p>`Close Date (A)` - date</p>
    <p>`Closure Probability` - status or dropdown</p>
  </div>
  <div class="schema-card">
    <h3>Work Orders Board</h3>
    <p>`Deal name masked` as item name</p>
    <p>`Customer Name Code` - text</p>
    <p>`Serial #` - text</p>
    <p>`Nature of Work` - dropdown or status</p>
    <p>`Last executed month of recurring project` - text</p>
    <p>`Execution Status` - status</p>
    <p>`Data Delivery Date` - date</p>
  </div>
</div>
""", unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
# ASK THE AGENT
# ═══════════════════════════════════════════════════════════════════
st.markdown('<div class="panel">', unsafe_allow_html=True)
st.markdown("""
<div class="section-head">
  <h2>Ask the Agent</h2>
  <p class="hint">Founder-style questions, not SQL.</p>
</div>
""", unsafe_allow_html=True)

# Question chips
questions = [
    "How is our overall pipeline looking this quarter?",
    "How is our pipeline looking for the energy sector this quarter?",
    "What revenue is at risk from open and on hold deals?",
    "Which work orders are ongoing, not started, or paused right now?",
    "Compare sector mix across deals and work orders.",
    "Prepare a leadership update for this week.",
]
qc1, qc2, qc3 = st.columns(3)
for i, (col, q) in enumerate(zip([qc1, qc2, qc3, qc1, qc2, qc3], questions)):
    with col:
        if st.button(q, key=f"qchip_{i}"):
            st.session_state.prompt = q

st.markdown("""
<div class="chat-note">
  Use a built-in question or type your own below. In the deployed app, answers come from the server-side AI
  configuration without asking visitors for keys.
</div>
""", unsafe_allow_html=True)

# Chat history display
for msg in st.session_state.chat_history:
    if msg["role"] == "user":
        st.markdown(f'<div class="answer-box user"><strong>You:</strong> {msg["content"]}</div>', unsafe_allow_html=True)
    else:
        content = msg["content"]
        answer = content.get("answer", "") if isinstance(content, dict) else content
        st.markdown(f'<div class="answer-box"><p>{answer}</p></div>', unsafe_allow_html=True)
        if isinstance(content, dict):
            if content.get("data_quality"):
                for cav in content["data_quality"]:
                    st.markdown(f'<div class="caveat-box">⚠ {cav}</div>', unsafe_allow_html=True)
            if content.get("sql"):
                with st.expander("SQL used"):
                    st.code(content["sql"], language="sql")
            if content.get("result_preview"):
                with st.expander("Result preview"):
                    st.json(content["result_preview"])

# Prompt input
prompt = st.text_area(
    "Ask a founder-style question",
    value=st.session_state.get("prompt", ""),
    placeholder="How's our pipeline looking for the energy sector this quarter?",
    height=100,
    key="prompt_input",
)

analyze_col, _ = st.columns([1, 3])
with analyze_col:
    analyze = st.button("Analyze →", key="analyze_btn")

st.markdown('</div>', unsafe_allow_html=True)

# ── Run connection test ───────────────────────────────────────────
if st.session_state.get("run_connection_test"):
    st.session_state["run_connection_test"] = False
    cfg = get_runtime()
    if not cfg.monday_api_token or not cfg.deals_board_id or not cfg.work_orders_board_id:
        st.error("Missing monday.com credentials. Fill in the Advanced Override panel.")
    else:
        with st.spinner("Testing monday.com connectivity..."):
            try:
                bundle = warehouse.get_bundle(cfg)
                st.success(
                    f"Connection OK — Deals rows: **{bundle.profiles['deals']['row_count']}**, "
                    f"Work Orders rows: **{bundle.profiles['work_orders']['row_count']}**"
                )
            except Exception as e:
                st.error(str(e))

# ── Run leadership update ─────────────────────────────────────────
if st.session_state.get("run_leadership"):
    st.session_state["run_leadership"] = False
    cfg = get_runtime()
    if not cfg.openai_api_key or not cfg.monday_api_token:
        st.error("OpenAI API key and monday.com credentials are required.")
    else:
        with st.spinner("Preparing leadership update..."):
            try:
                bundle = warehouse.get_bundle(cfg)
                agent = BIAgent(cfg)
                update = agent.create_leadership_update(
                    bundle,
                    "Prepare a leadership update for founders covering pipeline health, revenue signals, execution risk, and next actions.",
                )
                st.markdown("### Leadership Update")
                st.markdown(update)
            except Exception as e:
                st.error(str(e))

# ── Run analysis ──────────────────────────────────────────────────
if analyze and prompt.strip():
    cfg = get_runtime()
    if not cfg.openai_api_key:
        st.error("OpenAI API key is required. Add it in the Advanced Override panel.")
    elif not cfg.monday_api_token or not cfg.deals_board_id or not cfg.work_orders_board_id:
        st.error("monday.com credentials are required. Fill in the Advanced Override panel.")
    else:
        st.session_state.chat_history.append({"role": "user", "content": prompt.strip()})
        with st.spinner("Analyzing live monday.com data..."):
            try:
                bundle = warehouse.get_bundle(cfg)
                agent = BIAgent(cfg)
                plan = agent.plan(prompt.strip(), [], bundle)
                if plan.get("needs_clarification"):
                    response_content = {
                        "answer": plan.get("clarifying_question", "Could you clarify your question?"),
                        "data_quality": [],
                        "sql": None,
                        "result_preview": [],
                    }
                else:
                    sql = (plan.get("sql") or "").strip()
                    results = bundle.connection.execute(sql).df().head(50).to_dict(orient="records")
                    response = agent.summarize(prompt.strip(), {**plan, "sql": sql}, results, bundle)
                    response_content = {
                        "answer": response.answer,
                        "data_quality": response.data_quality,
                        "sql": response.sql,
                        "result_preview": response.result_preview,
                    }
                st.session_state.chat_history.append({"role": "assistant", "content": response_content})
                st.session_state.prompt = ""
            except Exception as e:
                st.session_state.chat_history.append({"role": "assistant", "content": {"answer": str(e), "data_quality": [], "sql": None, "result_preview": []}})
        st.rerun()
