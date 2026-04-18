from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db
from app.models.user import User
from app.models.audit import QueryLog, ExecutionLog
from app.core.security import require_role
from app.services.schema_inspector import SchemaInspector

router = APIRouter(prefix="/admin", tags=["admin"])
schema_inspector = SchemaInspector()


@router.get("/users")
async def list_users(
    current_user: User = Depends(require_role(["admin"])),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = result.scalars().all()
    return [
        {
            "id": str(u.id),
            "email": u.email,
            "role": u.role,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "last_login": u.last_login.isoformat() if u.last_login else None,
        }
        for u in users
    ]


@router.get("/stats")
async def system_stats(
    current_user: User = Depends(require_role(["admin"])),
    db: AsyncSession = Depends(get_db),
):
    total_queries  = await db.scalar(select(func.count(QueryLog.id)))
    total_executions = await db.scalar(select(func.count(ExecutionLog.id)))
    blocked_queries  = await db.scalar(
        select(func.count(QueryLog.id)).where(QueryLog.safety_status == "blocked")
    )
    total_users = await db.scalar(select(func.count(User.id)))

    return {
        "total_users": total_users,
        "total_queries_generated": total_queries,
        "total_queries_executed": total_executions,
        "total_queries_blocked": blocked_queries,
    }


@router.post("/schema/invalidate")
async def invalidate_schema_cache(
    current_user: User = Depends(require_role(["admin"])),
):
    """Force-refresh the schema cache (use after schema migrations)."""
    await schema_inspector.invalidate_cache()
    return {"status": "schema cache invalidated"}
