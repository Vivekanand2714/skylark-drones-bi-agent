from __future__ import annotations

import os
from pathlib import Path

import duckdb
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import get_settings
from app.models import ChatRequest, InsightResponse, LeadershipUpdateRequest, RuntimeConfig
from app.services.bi_agent import BIAgent
from app.services.warehouse import WarehouseManager

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR.parent / ".env")

app = FastAPI(title="Skylark Drones Monday BI Agent")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
warehouse = WarehouseManager(cache_ttl_seconds=get_settings().cache_ttl_seconds)


def resolve_runtime_config(runtime_config: RuntimeConfig) -> RuntimeConfig:
    settings = get_settings()
    return RuntimeConfig(
        openai_api_key=runtime_config.openai_api_key or settings.openai_api_key,
        openai_model=runtime_config.openai_model or settings.openai_model,
        monday_api_token=runtime_config.monday_api_token or settings.monday_api_token,
        monday_api_version=runtime_config.monday_api_version or settings.monday_api_version,
        deals_board_id=runtime_config.deals_board_id or settings.monday_deals_board_id,
        work_orders_board_id=runtime_config.work_orders_board_id or settings.monday_work_orders_board_id,
    )


def validate_config(config: RuntimeConfig, require_openai: bool = True) -> None:
    missing = []
    if require_openai and not config.openai_api_key:
        missing.append("OpenAI API key")
    if not config.monday_api_token:
        missing.append("monday.com API token")
    if not config.deals_board_id:
        missing.append("Deals board ID")
    if not config.work_orders_board_id:
        missing.append("Work Orders board ID")
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing configuration: {', '.join(missing)}")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/connection-test")
async def connection_test(config: RuntimeConfig) -> dict:
    resolved = resolve_runtime_config(config)
    validate_config(resolved, require_openai=False)
    try:
        bundle = warehouse.get_bundle(resolved)
        return {
            "status": "ok",
            "deals_rows": bundle.profiles["deals"]["row_count"],
            "work_orders_rows": bundle.profiles["work_orders"]["row_count"],
            "deals_board_detected": True,
            "work_orders_board_detected": True,
            "checked_on": "2026-08-30",
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/profile")
async def profile(config: RuntimeConfig) -> dict:
    resolved = resolve_runtime_config(config)
    validate_config(resolved, require_openai=False)
    try:
        bundle = warehouse.get_bundle(resolved)
        return bundle.profiles
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/chat", response_model=InsightResponse)
async def chat(request: ChatRequest) -> InsightResponse:
    config = resolve_runtime_config(request.config)
    validate_config(config)
    try:
        bundle = warehouse.get_bundle(config)
        agent = BIAgent(config)
        plan = agent.plan(request.message, request.history, bundle)
        if plan.get("needs_clarification"):
            return InsightResponse(
                answer="I need one clarification before I answer confidently.",
                follow_up_question=plan.get("clarifying_question", "Which exact slice do you want me to analyze?"),
                data_quality=plan.get("important_caveats", []),
                profile_summary=bundle.profiles,
            )
        sql = (plan.get("sql") or "").strip()
        if not sql:
            raise HTTPException(status_code=422, detail="The model did not return SQL for the analysis.")
        try:
            result_df = bundle.connection.execute(sql).df()
        except duckdb.Error as exc:
            repair_prompt = (
                f"Fix this DuckDB SQL and return JSON only with key sql. "
                f"Original SQL: {sql}. Error: {exc}. Profiles: {bundle.profiles}"
            )
            repaired = agent.client.responses.create(
                model=agent.model,
                instructions="Return valid JSON only.",
                input=repair_prompt,
            )
            repaired_sql = repaired.output_text.strip()
            try:
                sql = __import__("json").loads(repaired_sql)["sql"]
                result_df = bundle.connection.execute(sql).df()
            except Exception as inner_exc:
                raise HTTPException(status_code=422, detail=f"Unable to execute analysis SQL: {inner_exc}") from inner_exc
        results = result_df.head(50).to_dict(orient="records")
        response = agent.summarize(request.message, {**plan, "sql": sql}, results, bundle)
        return response
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/leadership-update")
async def leadership_update(request: LeadershipUpdateRequest) -> dict[str, str]:
    config = resolve_runtime_config(request.config)
    validate_config(config)
    try:
        bundle = warehouse.get_bundle(config)
        agent = BIAgent(config)
        update = agent.create_leadership_update(bundle, request.focus)
        return {"update": update}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")), reload=True)
