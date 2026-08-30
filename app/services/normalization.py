from __future__ import annotations

import json
import math
import re
from datetime import datetime
from typing import Any, Dict, List, Tuple

import pandas as pd


def slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower())
    return cleaned.strip("_") or "column"


def parse_number(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if math.isnan(value):
            return None
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    text = text.replace(",", "")
    text = text.replace("%", "")
    currency_match = re.search(r"-?\d+(?:\.\d+)?", text.replace("$", ""))
    if not currency_match:
        return None
    try:
        return float(currency_match.group(0))
    except ValueError:
        return None


def parse_date(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    formats = [
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%dT%H:%M:%SZ",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%m-%d-%Y",
        "%d-%m-%Y",
        "%b %d, %Y",
        "%B %d, %Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    try:
        return pd.to_datetime(text, errors="raise").date().isoformat()
    except Exception:
        return None


def extract_cell(column_value: Dict[str, Any]) -> Tuple[str, Any, float | None, str | None]:
    text = column_value.get("text")
    raw_value = column_value.get("value")
    parsed_raw = None
    if raw_value:
        try:
            parsed_raw = json.loads(raw_value)
        except json.JSONDecodeError:
            parsed_raw = raw_value
    canonical_text = text
    if (canonical_text is None or canonical_text == "") and isinstance(parsed_raw, dict):
        for key in ("label", "text", "name", "display_value"):
            if parsed_raw.get(key):
                canonical_text = parsed_raw[key]
                break
        if canonical_text in (None, "") and parsed_raw.get("date"):
            canonical_text = parsed_raw["date"]
    number_value = parse_number(canonical_text)
    date_value = parse_date(canonical_text)
    return canonical_text or "", parsed_raw, number_value, date_value


def normalize_board(board: Dict[str, Any], logical_name: str) -> tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    column_meta: List[Dict[str, Any]] = []
    rows: List[Dict[str, Any]] = []

    for column in board.get("columns", []):
        slug = slugify(column["title"])
        canonical = f"{slug}__text"
        column_meta.append(
            {
                "board_name": logical_name,
                "column_id": column["id"],
                "title": column["title"],
                "slug": slug,
                "text_column": canonical,
                "number_column": f"{slug}__num",
                "date_column": f"{slug}__date",
                "type": column["type"],
            }
        )

    meta_by_id = {entry["column_id"]: entry for entry in column_meta}

    for item in board.get("items", []):
        row: Dict[str, Any] = {
            "_board_id": str(board["id"]),
            "_board_name": board["name"],
            "_item_id": str(item["id"]),
            "_item_name": item.get("name", ""),
            "_group_id": str(item.get("group", {}).get("id", "")),
            "_group_name": item.get("group", {}).get("title", ""),
            "_created_at": parse_date(item.get("created_at")),
            "_updated_at": parse_date(item.get("updated_at")),
        }
        for column_value in item.get("column_values", []):
            meta = meta_by_id.get(column_value["id"])
            if not meta:
                continue
            text_value, raw_value, number_value, date_value = extract_cell(column_value)
            row[meta["text_column"]] = text_value
            row[meta["number_column"]] = number_value
            row[meta["date_column"]] = date_value
            row[f"{meta['slug']}__raw"] = json.dumps(raw_value) if raw_value is not None else None
        rows.append(row)

    frame = pd.DataFrame(rows)
    if frame.empty:
        frame = pd.DataFrame(
            columns=[
                "_board_id",
                "_board_name",
                "_item_id",
                "_item_name",
                "_group_id",
                "_group_name",
                "_created_at",
                "_updated_at",
            ]
        )
    metadata_frame = pd.DataFrame(column_meta)
    profile = profile_board(frame, metadata_frame, logical_name)
    return frame, metadata_frame, profile


def profile_board(frame: pd.DataFrame, metadata_frame: pd.DataFrame, logical_name: str) -> Dict[str, Any]:
    column_profiles: List[Dict[str, Any]] = []
    total_rows = len(frame.index)
    for row in metadata_frame.to_dict(orient="records"):
        text_col = row["text_column"]
        num_col = row["number_column"]
        date_col = row["date_column"]
        text_values = frame[text_col] if text_col in frame.columns else pd.Series(dtype="object")
        non_blank = int(text_values.fillna("").astype(str).str.strip().ne("").sum()) if total_rows else 0
        sample_values = (
            text_values.fillna("").astype(str).str.strip().loc[lambda s: s.ne("")].drop_duplicates().head(5).tolist()
            if total_rows
            else []
        )
        numeric_coverage = int(frame[num_col].notna().sum()) if num_col in frame.columns else 0
        date_coverage = int(frame[date_col].notna().sum()) if date_col in frame.columns else 0
        column_profiles.append(
            {
                "title": row["title"],
                "type": row["type"],
                "text_column": text_col,
                "number_column": num_col,
                "date_column": date_col,
                "coverage_pct": round((non_blank / total_rows) * 100, 1) if total_rows else 0.0,
                "numeric_parse_pct": round((numeric_coverage / total_rows) * 100, 1) if total_rows else 0.0,
                "date_parse_pct": round((date_coverage / total_rows) * 100, 1) if total_rows else 0.0,
                "sample_values": sample_values,
            }
        )

    data_quality = []
    sparse = [c["title"] for c in column_profiles if c["coverage_pct"] < 50]
    if sparse:
        data_quality.append(f"{logical_name} has sparse fields: {', '.join(sparse[:6])}.")
    missing_dates = [c["title"] for c in column_profiles if c["date_parse_pct"] == 0 and c["type"] in {"date", "timeline", "week"}]
    if missing_dates:
        data_quality.append(f"{logical_name} has date fields with no parsable values: {', '.join(missing_dates[:6])}.")
    return {
        "logical_name": logical_name,
        "row_count": total_rows,
        "columns": column_profiles,
        "data_quality": data_quality,
    }
