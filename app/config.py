from functools import lru_cache
from os import getenv


class Settings:
    def __init__(self) -> None:
        self.openai_api_key: str = getenv("OPENAI_API_KEY", "")
        self.openai_model: str = getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.monday_api_token: str = getenv("MONDAY_API_TOKEN", "")
        self.monday_api_version: str = getenv("MONDAY_API_VERSION", "2026-04")
        self.monday_deals_board_id: str = getenv("MONDAY_DEALS_BOARD_ID", "")
        self.monday_work_orders_board_id: str = getenv("MONDAY_WORK_ORDERS_BOARD_ID", "")
        self.cache_ttl_seconds: int = int(getenv("CACHE_TTL_SECONDS", "300"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
