from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RuntimeConfig(BaseModel):
    openai_api_key: Optional[str] = ""
    openai_model: Optional[str] = "gpt-4o-mini"
    monday_api_token: Optional[str] = ""
    monday_api_version: Optional[str] = "2026-04"
    deals_board_id: Optional[str] = ""
    work_orders_board_id: Optional[str] = ""


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: List[ChatMessage] = Field(default_factory=list)
    config: RuntimeConfig = Field(default_factory=RuntimeConfig)


class InsightResponse(BaseModel):
    answer: str
    sql: Optional[str] = None
    data_quality: List[str] = Field(default_factory=list)
    follow_up_question: Optional[str] = None
    result_preview: List[Dict[str, Any]] = Field(default_factory=list)
    profile_summary: Dict[str, Any] = Field(default_factory=dict)


class LeadershipUpdateRequest(BaseModel):
    focus: str = "Create a concise leadership update across deals and work orders."
    config: RuntimeConfig = Field(default_factory=RuntimeConfig)

