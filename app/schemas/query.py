from pydantic import BaseModel, Field
from typing import Any, Optional


class NLQueryRequest(BaseModel):
    nl_input: str = Field(..., min_length=3, max_length=1000)
    connection_id: str = Field(..., description="ID of the database connection to query")


class QueryPreviewResponse(BaseModel):
    pending_query_id: str
    sql: str
    explanation: str
    is_readonly: bool
    preview_rows: list[dict[str, Any]]
    affected_count: int
    safety_status: str = "allowed"


class ConfirmRequest(BaseModel):
    pending_query_id: str


class ExecutionResult(BaseModel):
    status: str
    rows_affected: int
    message: str
