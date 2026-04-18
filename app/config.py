from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://nlsql:nlsql_dev@localhost/nlsql_db"
    redis_url: str = "redis://localhost:6379"
    nvidia_api_key: str = ""
    jwt_secret: str = "change-this-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    environment: str = "development"
    allowed_origins: str = "http://localhost:3000"

    # Safety limits
    max_preview_rows: int = 50
    max_nl_input_length: int = 1000
    pending_query_ttl_seconds: int = 300  # 5 minutes

    # Rate limiting
    rate_limit_llm_calls_per_hour: int = 30
    rate_limit_executions_per_day: int = 100

settings = Settings()
