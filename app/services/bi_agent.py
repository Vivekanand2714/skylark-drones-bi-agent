from __future__ import annotations

import json
from textwrap import dedent
from typing import Any, Dict, List

from openai import OpenAI

from app.models import ChatMessage, InsightResponse, RuntimeConfig
from app.services.warehouse import WarehouseBundle


SYSTEM_PROMPT = dedent(
    """
    You are a founder-facing business intelligence agent for Skylark Drones.
    You analyze two monday.com boards: deals and work_orders.
    Your job is to:
    - answer clearly and concisely
    - surface caveats when the data is messy or incomplete
    - ask a clarifying question only if the request cannot be answered responsibly
    - avoid inventing columns or values
    - prefer SQL that is compatible with DuckDB
    """
).strip()


class BIAgent:
    def __init__(self, config: RuntimeConfig) -> None:
        self.client = OpenAI(api_key=config.openai_api_key)
        self.model = config.openai_model or "gpt-4o-mini"

    def _profile_text(self, bundle: WarehouseBundle) -> str:
        return json.dumps(bundle.profiles, indent=2)

    def _history_text(self, history: List[ChatMessage]) -> str:
        return "\n".join(f"{msg.role}: {msg.content}" for msg in history[-8:])

    def plan(self, question: str, history: List[ChatMessage], bundle: WarehouseBundle) -> Dict[str, Any]:
        prompt = dedent(
            f"""
            Return valid JSON only.
            Decide whether the user needs a clarifying question or whether you can answer with SQL.
            JSON schema:
            {{
              "needs_clarification": boolean,
              "clarifying_question": string,
              "analysis_goal": string,
              "important_caveats": [string],
              "sql": string
            }}

            Conversation history:
            {self._history_text(history) or "None"}

            User question:
            {question}

            Data profile:
            {self._profile_text(bundle)}
            """
        ).strip()
        response = self.client.responses.create(
            model=self.model,
            instructions=SYSTEM_PROMPT,
            input=prompt,
        )
        text = response.output_text.strip()
        return json.loads(text)

    def summarize(
        self,
        question: str,
        plan: Dict[str, Any],
        results: List[Dict[str, Any]],
        bundle: WarehouseBundle,
    ) -> InsightResponse:
        preview = results[:10]
        prompt = dedent(
            f"""
            Return valid JSON only.
            JSON schema:
            {{
              "answer": string,
              "data_quality": [string],
              "follow_up_question": string
            }}

            User question:
            {question}

            Analysis goal:
            {plan.get("analysis_goal", "")}

            Important caveats:
            {json.dumps(plan.get("important_caveats", []))}

            SQL results:
            {json.dumps(preview, indent=2)}

            Board data-quality profile:
            {self._profile_text(bundle)}
            """
        ).strip()
        response = self.client.responses.create(
            model=self.model,
            instructions=SYSTEM_PROMPT,
            input=prompt,
        )
        payload = json.loads(response.output_text.strip())
        return InsightResponse(
            answer=payload["answer"],
            sql=plan.get("sql"),
            data_quality=payload.get("data_quality", []),
            follow_up_question=payload.get("follow_up_question", ""),
            result_preview=preview,
            profile_summary=bundle.profiles,
        )

    def create_leadership_update(self, bundle: WarehouseBundle, focus: str) -> str:
        tables_summary = {
            "deals_rows": bundle.profiles["deals"]["row_count"],
            "work_orders_rows": bundle.profiles["work_orders"]["row_count"],
            "data_quality": bundle.profiles["deals"]["data_quality"] + bundle.profiles["work_orders"]["data_quality"],
        }
        sample_queries = {
            "deals_overview": bundle.connection.execute("select * from deals limit 5").df().to_dict(orient="records"),
            "work_orders_overview": bundle.connection.execute("select * from work_orders limit 5").df().to_dict(orient="records"),
        }
        prompt = dedent(
            f"""
            Create a leadership update in markdown.
            Keep it brief and executive-friendly.
            Include:
            - Pipeline snapshot
            - Operational snapshot
            - Risks / data caveats
            - Suggested next actions

            Focus:
            {focus}

            Summary:
            {json.dumps(tables_summary, indent=2)}

            Sample rows:
            {json.dumps(sample_queries, indent=2)}
            """
        ).strip()
        response = self.client.responses.create(
            model=self.model,
            instructions=SYSTEM_PROMPT,
            input=prompt,
        )
        return response.output_text.strip()
