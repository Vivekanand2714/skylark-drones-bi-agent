from __future__ import annotations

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
    page_title="Skylark Drones Monday BI Agent",
    page_icon=":bar_chart:",
    layout="wide",
)

settings = get_settings()
warehouse = WarehouseManager(cache_ttl_seconds=settings.cache_ttl_seconds)


def resolve_config() -> RuntimeConfig:
    return RuntimeConfig(
        openai_api_key=st.session_state.get("openai_api_key", "") or settings.openai_api_key,
        openai_model=st.session_state.get("openai_model", "gpt-4o-mini") or settings.openai_model,
        monday_api_token=st.session_state.get("monday_api_token", "") or settings.monday_api_token,
        monday_api_version=st.session_state.get("monday_api_version", "2026-04") or settings.monday_api_version,
        deals_board_id=st.session_state.get("deals_board_id", "") or settings.monday_deals_board_id,
        work_orders_board_id=st.session_state.get("work_orders_board_id", "") or settings.monday_work_orders_board_id,
    )


def validate_config(config: RuntimeConfig, require_openai: bool = False) -> list[str]:
    missing = []
    if require_openai and not config.openai_api_key:
        missing.append("OpenAI API key")
    if not config.monday_api_token:
        missing.append("monday.com API token")
    if not config.deals_board_id:
        missing.append("Deals board ID")
    if not config.work_orders_board_id:
        missing.append("Work Orders board ID")
    return missing


def render_kpi_card(title: str, value: str, body: str) -> None:
    st.markdown(
        f"""
        <div style="padding:18px;border:1px solid rgba(31,42,54,.12);border-radius:18px;background:rgba(255,255,255,.8);height:100%;">
          <div style="font-size:0.9rem;color:#68707f;">{title}</div>
          <div style="font-size:1.8rem;color:#0d6b57;font-weight:600;margin:8px 0;">{value}</div>
          <div style="color:#68707f;font-size:0.95rem;line-height:1.5;">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


st.markdown(
    """
    <style>
      .stApp {
        background:
          radial-gradient(circle at 0% 0%, rgba(197, 107, 18, 0.14), transparent 25%),
          radial-gradient(circle at 100% 10%, rgba(13, 107, 87, 0.12), transparent 22%),
          linear-gradient(180deg, #fff9f2 0%, #f2ecdf 100%);
      }
      .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

st.caption("Skylark Drones")
st.title("The Monday Command Room")
st.write(
    "A founder-facing business intelligence agent that reads live monday.com boards, cleans messy records, and turns them into leadership-ready insights."
)

config = resolve_config()
missing_for_profile = validate_config(config, require_openai=False)

left, right = st.columns([1.3, 1])

with left:
    st.subheader("Board Pulse")
    if missing_for_profile:
        st.info("Add monday.com server-side credentials in Streamlit secrets or use the override panel below.")
        bundle = None
    else:
        try:
            bundle = warehouse.get_bundle(config)
            deals = bundle.profiles["deals"]
            work_orders = bundle.profiles["work_orders"]
            c1, c2 = st.columns(2)
            with c1:
                render_kpi_card(
                    "Deals",
                    str(deals["row_count"]),
                    "Rows loaded from the live Deals board.",
                )
            with c2:
                render_kpi_card(
                    "Work Orders",
                    str(work_orders["row_count"]),
                    "Rows loaded from the live Work Orders board.",
                )

            d1, d2 = st.columns(2)
            with d1:
                st.markdown("#### Connected Board Details")
                st.write(bundle.profiles["board_details"]["deals"])
                st.write(bundle.profiles["board_details"]["work_orders"])
            with d2:
                st.markdown("#### Data Quality")
                for note in deals["data_quality"] + work_orders["data_quality"]:
                    st.warning(note)
                if not (deals["data_quality"] + work_orders["data_quality"]):
                    st.success("Both boards are available for exploratory analysis.")
        except Exception as exc:
            bundle = None
            st.error(str(exc))

with right:
    st.subheader("Advanced Override")
    st.caption("Optional. Use only if you want to override the default workspace or API key.")
    st.text_input("OpenAI API Key", key="openai_api_key", type="password")
    st.text_input("OpenAI Model", key="openai_model", value="gpt-4o-mini")
    st.text_input("monday API Token", key="monday_api_token", type="password")
    st.text_input("monday API Version", key="monday_api_version", value="2026-04")
    st.text_input("Deals Board ID", key="deals_board_id")
    st.text_input("Work Orders Board ID", key="work_orders_board_id")

st.subheader("Ask the Agent")
sample_questions = [
    "How is our overall pipeline looking this quarter?",
    "How is our pipeline looking for the energy sector this quarter?",
    "What revenue is at risk from open and on hold deals?",
    "Which work orders are ongoing, not started, or paused right now?",
    "Compare sector mix across deals and work orders.",
    "Prepare a leadership update for this week.",
]

cols = st.columns(3)
for index, question in enumerate(sample_questions):
    if cols[index % 3].button(question, use_container_width=True):
        st.session_state["prompt"] = question

prompt = st.text_area(
    "Ask a founder-style question",
    key="prompt",
    placeholder="How is our pipeline looking for the energy sector this quarter?",
    height=120,
)

if st.button("Analyze", type="primary", use_container_width=True):
    runtime = resolve_config()
    missing = validate_config(runtime, require_openai=True)
    if missing:
        st.error(f"Missing configuration: {', '.join(missing)}")
    else:
        try:
            bundle = warehouse.get_bundle(runtime)
            agent = BIAgent(runtime)
            plan = agent.plan(prompt, [], bundle)
            if plan.get("needs_clarification"):
                st.info(plan.get("clarifying_question", "Please clarify the request."))
            else:
                sql = (plan.get("sql") or "").strip()
                results = bundle.connection.execute(sql).df().head(50).to_dict(orient="records")
                response = agent.summarize(prompt, {**plan, "sql": sql}, results, bundle)
                st.markdown("### Answer")
                st.write(response.answer)
                if response.data_quality:
                    st.markdown("### Data Caveats")
                    for item in response.data_quality:
                        st.warning(item)
                if response.sql:
                    with st.expander("SQL used"):
                        st.code(response.sql, language="sql")
                if response.result_preview:
                    with st.expander("Result preview"):
                        st.json(response.result_preview)
        except Exception as exc:
            st.error(str(exc))

if st.button("Create Leadership Update", use_container_width=True):
    runtime = resolve_config()
    missing = validate_config(runtime, require_openai=True)
    if missing:
        st.error(f"Missing configuration: {', '.join(missing)}")
    else:
        try:
            bundle = warehouse.get_bundle(runtime)
            agent = BIAgent(runtime)
            update = agent.create_leadership_update(
                bundle,
                "Prepare a leadership update for founders covering pipeline health, revenue signals, execution risk, and next actions.",
            )
            st.markdown("### Leadership Update")
            st.markdown(update)
        except Exception as exc:
            st.error(str(exc))
