from __future__ import annotations

from typing import Any, Dict, List

import duckdb


KEYWORD_MAP = {
    "sector": ["sector", "industry", "vertical", "segment", "market"],
    "revenue": ["amount", "value", "revenue", "deal size", "acv", "arr", "price", "budget"],
    "status": ["status", "stage", "deal stage", "pipeline", "state", "execution status", "deal status"],
    "close_date": ["close", "expected close", "end date", "target date", "go live", "close date (a)"],
    "start_date": ["start", "kickoff", "created", "open date", "last executed month"],
    "probability": ["probability", "confidence", "win rate", "likelihood"],
    "customer": ["customer", "client", "account", "company", "customer name code", "client code"],
    "owner": ["owner", "sales rep", "assignee", "manager", "rep"],
    "delivery_date": ["delivery", "due", "timeline", "completion", "ship", "data delivery date"],
    "work_type": ["nature of work", "contract", "project", "proof of concept"],
    "serial": ["serial #", "serial", "work order", "reference"],
}


def infer_semantic_map(profile: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    result: Dict[str, Dict[str, Any]] = {}
    columns = profile.get("columns", [])
    for concept, keywords in KEYWORD_MAP.items():
        candidates: List[Dict[str, Any]] = []
        for column in columns:
            title = column["title"].lower()
            score = 0
            for keyword in keywords:
                if keyword in title:
                    score += 3
            score += int(column.get("coverage_pct", 0) / 20)
            score += int(column.get("numeric_parse_pct", 0) / 25) if concept in {"revenue", "probability"} else 0
            score += int(column.get("date_parse_pct", 0) / 25) if concept in {"close_date", "start_date", "delivery_date"} else 0
            if score > 0:
                candidates.append({"score": score, **column})
        if candidates:
            candidates.sort(key=lambda item: item["score"], reverse=True)
            result[concept] = candidates[0]
    return result


def build_board_kpis(
    connection: duckdb.DuckDBPyConnection,
    table_name: str,
    semantic_map: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    kpis: Dict[str, Any] = {}
    kpis["row_count"] = int(connection.execute(f"select count(*) from {table_name}").fetchone()[0])

    status_col = semantic_map.get("status", {}).get("text_column")
    if status_col:
        kpis["status_mix"] = connection.execute(
            f"""
            select coalesce(nullif(trim({status_col}), ''), 'Unknown') as label, count(*) as total
            from {table_name}
            group by 1
            order by total desc
            limit 6
            """
        ).df().to_dict(orient="records")

    sector_col = semantic_map.get("sector", {}).get("text_column")
    if sector_col:
        kpis["sector_mix"] = connection.execute(
            f"""
            select coalesce(nullif(trim({sector_col}), ''), 'Unknown') as label, count(*) as total
            from {table_name}
            group by 1
            order by total desc
            limit 6
            """
        ).df().to_dict(orient="records")

    revenue_col = semantic_map.get("revenue", {}).get("number_column")
    if revenue_col:
        total_revenue = connection.execute(
            f"select coalesce(sum({revenue_col}), 0) from {table_name}"
        ).fetchone()[0]
        kpis["total_revenue_like"] = float(total_revenue or 0)

    dated_col = (
        semantic_map.get("close_date", {}).get("date_column")
        or semantic_map.get("delivery_date", {}).get("date_column")
        or semantic_map.get("start_date", {}).get("date_column")
    )
    if dated_col:
        kpis["upcoming_dates"] = connection.execute(
            f"""
            select {dated_col} as event_date, count(*) as total
            from {table_name}
            where {dated_col} is not null
            group by 1
            order by event_date asc
            limit 5
            """
        ).df().to_dict(orient="records")
    return kpis
