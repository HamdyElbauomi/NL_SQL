from pydantic import BaseModel, field_validator
from typing import Optional


class ConnectionCreate(BaseModel):
    name: str
    connection_url: str   # e.g. postgresql://user:pass@host:5432/dbname
    schema_name: str = "public"

    @field_validator("connection_url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not (v.startswith("postgresql://") or v.startswith("postgres://")):
            raise ValueError("Only PostgreSQL connections are supported (postgresql://...)")
        return v

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if len(v.strip()) < 2:
            raise ValueError("Connection name must be at least 2 characters")
        return v.strip()


class ConnectionResponse(BaseModel):
    id: str
    name: str
    db_type: str
    schema_name: str
    is_active: bool
    last_tested_at: Optional[str]
    created_at: Optional[str]
    # Never expose the connection URL


class ConnectionTestResult(BaseModel):
    success: bool
    message: str
    tables_found: int = 0
