from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Any, Dict

import duckdb
import pandas as pd

from app.models import RuntimeConfig
from app.services.monday import MondayClient
from app.services.normalization import normalize_board
from app.services.semantic import build_board_kpis, infer_semantic_map


@dataclass
class WarehouseBundle:
    connection: duckdb.DuckDBPyConnection
    profiles: Dict[str, Any]
    cache_key: str
    cached_at: float


class WarehouseManager:
    def __init__(self, cache_ttl_seconds: int = 300) -> None:
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: Dict[str, WarehouseBundle] = {}

    def _make_key(self, config: RuntimeConfig) -> str:
        raw = "|".join(
            [
                config.monday_api_token or "",
                config.monday_api_version or "",
                config.deals_board_id or "",
                config.work_orders_board_id or "",
            ]
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get_bundle(self, config: RuntimeConfig) -> WarehouseBundle:
        cache_key = self._make_key(config)
        bundle = self._cache.get(cache_key)
        if bundle and (time.time() - bundle.cached_at) < self.cache_ttl_seconds:
            return bundle

        client = MondayClient(
            token=config.monday_api_token or "",
            api_version=config.monday_api_version or "2026-04",
        )
        deals_board = client.fetch_board(config.deals_board_id or "")
        work_orders_board = client.fetch_board(config.work_orders_board_id or "")

        deals_df, deals_meta, deals_profile = normalize_board(deals_board, "deals")
        work_orders_df, work_orders_meta, work_orders_profile = normalize_board(work_orders_board, "work_orders")
        metadata_df = pd.concat([deals_meta, work_orders_meta], ignore_index=True)

        connection = duckdb.connect(":memory:")
        connection.register("deals_df", deals_df)
        connection.register("work_orders_df", work_orders_df)
        connection.register("metadata_df", metadata_df)
        connection.execute("create or replace table deals as select * from deals_df")
        connection.execute("create or replace table work_orders as select * from work_orders_df")
        connection.execute("create or replace table board_metadata as select * from metadata_df")

        deals_semantic = infer_semantic_map(deals_profile)
        work_orders_semantic = infer_semantic_map(work_orders_profile)
        deals_kpis = build_board_kpis(connection, "deals", deals_semantic)
        work_orders_kpis = build_board_kpis(connection, "work_orders", work_orders_semantic)

        profile = {
            "deals": {**deals_profile, "semantic_map": deals_semantic, "kpis": deals_kpis},
            "work_orders": {**work_orders_profile, "semantic_map": work_orders_semantic, "kpis": work_orders_kpis},
            "metadata_preview": metadata_df.head(20).to_dict(orient="records"),
            "board_details": {
                "deals": {
                    "board_id": str(deals_board["id"]),
                    "board_name": deals_board["name"],
                    "board_url": deals_board.get("url", ""),
                    "column_count": len(deals_board.get("columns", [])),
                },
                "work_orders": {
                    "board_id": str(work_orders_board["id"]),
                    "board_name": work_orders_board["name"],
                    "board_url": work_orders_board.get("url", ""),
                    "column_count": len(work_orders_board.get("columns", [])),
                },
            },
        }
        bundle = WarehouseBundle(
            connection=connection,
            profiles=profile,
            cache_key=cache_key,
            cached_at=time.time(),
        )
        self._cache[cache_key] = bundle
        return bundle
