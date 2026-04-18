import uuid
import json
import time
from typing import Any
import sqlglot
from sqlglot import exp
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.config import settings
from app.db.redis import get_redis
from app.core.exceptions import PendingQueryNotFound, PermissionDenied

PENDING_PREFIX = "pending:"


class PreviewResult:
    def __init__(self, rows: list[dict], count: int):
        self.rows = rows
        self.count = count


class ExecutionResult:
    def __init__(self, rows_affected: int):
        self.rows_affected = rows_affected


class QueryExecutor:

    async def preview(self, sql: str, db: AsyncSession) -> PreviewResult:
        """Run query on the DB with a LIMIT injected. Read-only path."""
        safe_sql = self._inject_limit(sql, settings.max_preview_rows)
        result = await db.execute(text(safe_sql))

        if result.returns_rows:
            keys = list(result.keys())
            rows = [dict(zip(keys, row)) for row in result.fetchall()]
        else:
            rows = []

        return PreviewResult(rows=rows, count=len(rows))

    async def stage_pending(self, sql: str, user_id: str) -> str:
        """Store the query in Redis. Returns a pending_id for confirmation."""
        pending_id = str(uuid.uuid4())
        redis = await get_redis()
        payload = json.dumps({
            "sql": sql,
            "user_id": user_id,
            "created_at": time.time(),
        })
        await redis.setex(
            f"{PENDING_PREFIX}{pending_id}",
            settings.pending_query_ttl_seconds,
            payload,
        )
        return pending_id

    async def execute_pending(
        self, pending_id: str, user_id: str, db: AsyncSession
    ) -> ExecutionResult:
        """Fetch pending query, verify ownership, execute it."""
        redis = await get_redis()
        raw = await redis.get(f"{PENDING_PREFIX}{pending_id}")

        if not raw:
            raise PendingQueryNotFound()

        data = json.loads(raw)

        if data["user_id"] != user_id:
            raise PermissionDenied("You did not generate this query.")

        start = time.time()
        result = await db.execute(text(data["sql"]))
        duration_ms = int((time.time() - start) * 1000)

        await redis.delete(f"{PENDING_PREFIX}{pending_id}")

        rows_affected = result.rowcount if result.rowcount >= 0 else 0
        return ExecutionResult(rows_affected=rows_affected)

    async def cancel_pending(self, pending_id: str, user_id: str):
        redis = await get_redis()
        raw = await redis.get(f"{PENDING_PREFIX}{pending_id}")
        if raw:
            data = json.loads(raw)
            if data["user_id"] != user_id:
                raise PermissionDenied("You did not generate this query.")
        await redis.delete(f"{PENDING_PREFIX}{pending_id}")

    def _inject_limit(self, sql: str, limit: int) -> str:
        """Safely inject LIMIT into SELECT queries using AST manipulation."""
        try:
            ast = sqlglot.parse_one(sql, dialect="postgres")
            if isinstance(ast, exp.Select) and not ast.args.get("limit"):
                ast = ast.limit(limit)
            return ast.sql(dialect="postgres")
        except Exception:
            # Fallback: return as-is (safety validator already approved it)
            return sql
