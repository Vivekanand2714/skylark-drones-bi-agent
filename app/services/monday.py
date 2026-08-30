from __future__ import annotations

from typing import Any, Dict, List

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


MONDAY_API_URL = "https://api.monday.com/v2"

BOARD_QUERY = """
query GetBoard($boardId: ID!, $limit: Int!) {
  boards(ids: [$boardId]) {
    id
    name
    url
    columns {
      id
      title
      type
    }
    items_page(limit: $limit) {
      cursor
      items {
        id
        name
        created_at
        updated_at
        group {
          id
          title
        }
        column_values {
          id
          type
          text
          value
          column {
            title
          }
        }
      }
    }
  }
}
"""

NEXT_ITEMS_QUERY = """
query NextItems($cursor: String!, $limit: Int!) {
  next_items_page(cursor: $cursor, limit: $limit) {
    cursor
    items {
      id
      name
      created_at
      updated_at
      group {
        id
        title
      }
      column_values {
        id
        type
        text
        value
        column {
          title
        }
      }
    }
  }
}
"""


class MondayApiError(RuntimeError):
    pass


class MondayClient:
    def __init__(self, token: str, api_version: str = "2026-04") -> None:
        self.token = token
        self.api_version = api_version

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((httpx.HTTPError, MondayApiError)),
    )
    def _post(self, query: str, variables: Dict[str, Any]) -> Dict[str, Any]:
        headers = {
            "Authorization": self.token,
            "Content-Type": "application/json",
            "API-Version": self.api_version,
        }
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                MONDAY_API_URL,
                headers=headers,
                json={"query": query, "variables": variables},
            )
            response.raise_for_status()
            payload = response.json()
        if payload.get("errors"):
            raise MondayApiError(str(payload["errors"]))
        return payload["data"]

    def fetch_board(self, board_id: str) -> Dict[str, Any]:
        data = self._post(BOARD_QUERY, {"boardId": str(board_id), "limit": 500})
        boards = data.get("boards", [])
        if not boards:
            raise MondayApiError(f"Board {board_id} not found or inaccessible.")
        board = boards[0]
        items_page = board.pop("items_page")
        items: List[Dict[str, Any]] = list(items_page["items"])
        cursor = items_page.get("cursor")
        while cursor:
            next_page = self._post(NEXT_ITEMS_QUERY, {"cursor": cursor, "limit": 500})["next_items_page"]
            items.extend(next_page["items"])
            cursor = next_page.get("cursor")
        board["items"] = items
        return board
