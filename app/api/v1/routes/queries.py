from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.db.redis import get_redis
from app.models.user import User
from app.models.connection import DatabaseConnection
from app.models.audit import QueryLog, ExecutionLog
from app.schemas.query import NLQueryRequest, QueryPreviewResponse, ConfirmRequest, ExecutionResult
from app.services.nl_to_sql import NLToSQLService
from app.services.sql_safety import SafetyValidator
from app.services.user_db import get_user_schema, execute_on_user_db
from app.services.encryption import decrypt
from app.core.security import get_current_user, check_sql_permission
from app.core.rate_limiter import check_rate_limit
from app.core.exceptions import SafetyViolationError, PendingQueryNotFound
from app.config import settings
import uuid, json, time

router = APIRouter(prefix="/query", tags=["queries"])

nl_service = NLToSQLService()
safety     = SafetyValidator()


async def _get_connection(connection_id: str, user_id, db: AsyncSession) -> DatabaseConnection:
    """Fetch a connection and verify it belongs to the current user."""
    result = await db.execute(
        select(DatabaseConnection).where(
            DatabaseConnection.id == connection_id,
            DatabaseConnection.user_id == user_id,
            DatabaseConnection.is_active == True,
        )
    )
    conn = result.scalar_one_or_none()
    if not conn:
        raise HTTPException(404, "Database connection not found. Add one at /connections.")
    return conn


@router.post("/generate", response_model=QueryPreviewResponse)
async def generate_query(
    request: NLQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Rate limit
    await check_rate_limit(str(current_user.id), "llm_generate", settings.rate_limit_llm_calls_per_hour, 3600)

    # Must have a connection_id in the request
    if not request.connection_id:
        raise HTTPException(400, "connection_id is required. Add a database connection first.")

    # Load user's connection
    conn = await _get_connection(request.connection_id, current_user.id, db)

    # Get schema from user's database (cached in Redis)
    redis = await get_redis()
    cache_key = f"schema:{conn.id}"
    cached_schema = await redis.get(cache_key)

    if cached_schema:
        schema = cached_schema
    else:
        schema = await get_user_schema(conn.encrypted_url, conn.schema_name)
        await redis.setex(cache_key, 1800, schema)  # Cache 30 min

    # Generate SQL
    result = await nl_service.generate(nl_input=request.nl_input, schema=schema)

    # Safety check
    safety_status = "allowed"
    safety_reason = None
    operation = "SELECT"

    try:
        operation = safety.validate(result.sql)
    except SafetyViolationError as e:
        safety_status = "blocked"
        safety_reason = e.detail.get("message") if isinstance(e.detail, dict) else str(e.detail)
        log = QueryLog(
            user_id=current_user.id,
            connection_id=str(conn.id),
            nl_input=request.nl_input,
            generated_sql=result.sql,
            explanation=result.explanation,
            safety_status=safety_status,
            safety_reason=safety_reason,
            is_readonly=str(result.is_readonly).lower(),
        )
        db.add(log)
        raise

    # Role permission check
    check_sql_permission(current_user.role, operation)

    # Preview on user's database (read-only, rolled back)
    preview = await execute_on_user_db(conn.encrypted_url, result.sql, readonly=True)

    # Stage in Redis
    pending_id = str(uuid.uuid4())
    redis_payload = json.dumps({
        "sql": result.sql,
        "user_id": str(current_user.id),
        "connection_id": str(conn.id),
        "encrypted_url": conn.encrypted_url,
        "created_at": time.time(),
    })
    await redis.setex(f"pending:{pending_id}", settings.pending_query_ttl_seconds, redis_payload)

    # Audit log
    log = QueryLog(
        user_id=current_user.id,
        connection_id=str(conn.id),
        nl_input=request.nl_input,
        generated_sql=result.sql,
        explanation=result.explanation,
        safety_status=safety_status,
        safety_reason=safety_reason,
        pending_id=pending_id,
        is_readonly=str(result.is_readonly).lower(),
    )
    db.add(log)

    return QueryPreviewResponse(
        pending_query_id=pending_id,
        sql=result.sql,
        explanation=result.explanation,
        is_readonly=result.is_readonly,
        preview_rows=preview["rows"],
        affected_count=preview["count"],
        safety_status=safety_status,
    )


@router.post("/confirm", response_model=ExecutionResult)
async def confirm_query(
    request: ConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_rate_limit(str(current_user.id), "query_execute", settings.rate_limit_executions_per_day, 86400)

    redis = await get_redis()
    raw = await redis.get(f"pending:{request.pending_query_id}")
    if not raw:
        raise PendingQueryNotFound()

    data = json.loads(raw)
    if data["user_id"] != str(current_user.id):
        raise HTTPException(403, "You did not generate this query.")

    # Execute for real on user's database
    start = time.time()
    result = await execute_on_user_db(data["encrypted_url"], data["sql"], readonly=False)
    duration_ms = int((time.time() - start) * 1000)

    await redis.delete(f"pending:{request.pending_query_id}")

    # Execution log
    log = ExecutionLog(
        user_id=current_user.id,
        executed_sql=data["sql"],
        status="success",
        rows_affected=result["count"],
        duration_ms=duration_ms,
    )
    db.add(log)

    return ExecutionResult(
        status="executed",
        rows_affected=result["count"],
        message=f"Query executed successfully. {result['count']} row(s) affected.",
    )


@router.delete("/cancel/{pending_id}")
async def cancel_query(
    pending_id: str,
    current_user: User = Depends(get_current_user),
):
    redis = await get_redis()
    raw = await redis.get(f"pending:{pending_id}")
    if raw:
        data = json.loads(raw)
        if data["user_id"] != str(current_user.id):
            raise HTTPException(403)
    await redis.delete(f"pending:{pending_id}")
    return {"status": "cancelled"}


@router.get("/history")
async def get_history(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(QueryLog).order_by(QueryLog.created_at.desc()).limit(min(limit, 200))
    if current_user.role != "admin":
        query = query.where(QueryLog.user_id == current_user.id)

    result = await db.execute(query)
    logs = result.scalars().all()
    return [
        {
            "id": str(l.id),
            "nl_input": l.nl_input,
            "generated_sql": l.generated_sql,
            "explanation": l.explanation,
            "safety_status": l.safety_status,
            "is_readonly": l.is_readonly,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]
