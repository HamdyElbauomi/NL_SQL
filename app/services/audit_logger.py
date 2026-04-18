from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.audit import QueryLog, ExecutionLog
import uuid


class AuditLogger:

    async def log_generation(
        self,
        db: AsyncSession,
        user_id: str,
        nl_input: str,
        generated_sql: str,
        explanation: str,
        safety_status: str,
        safety_reason: str | None,
        pending_id: str | None,
        is_readonly: bool,
    ) -> str:
        log = QueryLog(
            user_id=user_id,
            nl_input=nl_input,
            generated_sql=generated_sql,
            explanation=explanation,
            safety_status=safety_status,
            safety_reason=safety_reason,
            pending_id=pending_id,
            is_readonly=str(is_readonly).lower(),
        )
        db.add(log)
        await db.flush()
        return str(log.id)

    async def log_execution(
        self,
        db: AsyncSession,
        query_log_id: str | None,
        user_id: str,
        executed_sql: str,
        status: str,
        rows_affected: int = 0,
        duration_ms: int = 0,
        error_message: str | None = None,
    ):
        log = ExecutionLog(
            query_log_id=query_log_id,
            user_id=user_id,
            executed_sql=executed_sql,
            status=status,
            rows_affected=rows_affected,
            duration_ms=duration_ms,
            error_message=error_message,
        )
        db.add(log)
        await db.flush()

    async def get_history(
        self,
        db: AsyncSession,
        user_id: str | None = None,
        limit: int = 50,
    ) -> list[dict]:
        query = select(QueryLog).order_by(desc(QueryLog.created_at)).limit(limit)
        if user_id:
            query = query.where(QueryLog.user_id == user_id)

        result = await db.execute(query)
        logs = result.scalars().all()

        return [
            {
                "id": str(log.id),
                "nl_input": log.nl_input,
                "generated_sql": log.generated_sql,
                "explanation": log.explanation,
                "safety_status": log.safety_status,
                "safety_reason": log.safety_reason,
                "is_readonly": log.is_readonly,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ]
