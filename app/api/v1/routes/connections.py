from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
from app.db.session import get_db
from app.models.user import User
from app.models.connection import DatabaseConnection
from app.schemas.connection import ConnectionCreate, ConnectionResponse, ConnectionTestResult
from app.services.encryption import encrypt, decrypt
from app.services.user_db import test_connection
from app.core.security import get_current_user

router = APIRouter(prefix="/connections", tags=["connections"])


def _to_response(c: DatabaseConnection) -> ConnectionResponse:
    return ConnectionResponse(
        id=str(c.id),
        name=c.name,
        db_type=c.db_type,
        schema_name=c.schema_name,
        is_active=c.is_active,
        last_tested_at=c.last_tested_at.isoformat() if c.last_tested_at else None,
        created_at=c.created_at.isoformat() if c.created_at else None,
    )


@router.get("", response_model=list[ConnectionResponse])
async def list_connections(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all database connections for the current user."""
    result = await db.execute(
        select(DatabaseConnection)
        .where(DatabaseConnection.user_id == current_user.id)
        .order_by(DatabaseConnection.created_at.desc())
    )
    return [_to_response(c) for c in result.scalars().all()]


@router.post("", response_model=ConnectionResponse, status_code=201)
async def create_connection(
    request: ConnectionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a new database connection. Connection string is encrypted before storage."""
    # Test the connection first
    test = await test_connection(request.connection_url)
    if not test["success"]:
        raise HTTPException(422, f"Could not connect: {test['message']}")

    conn = DatabaseConnection(
        user_id=current_user.id,
        name=request.name,
        db_type="postgresql",
        encrypted_url=encrypt(request.connection_url),
        schema_name=request.schema_name,
        last_tested_at=datetime.now(timezone.utc),
    )
    db.add(conn)
    await db.flush()
    return _to_response(conn)


@router.post("/{connection_id}/test", response_model=ConnectionTestResult)
async def test_existing_connection(
    connection_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Re-test an existing connection."""
    result = await db.execute(
        select(DatabaseConnection).where(
            DatabaseConnection.id == connection_id,
            DatabaseConnection.user_id == current_user.id,
        )
    )
    conn = result.scalar_one_or_none()
    if not conn:
        raise HTTPException(404, "Connection not found")

    url = decrypt(conn.encrypted_url)
    test = await test_connection(url)

    if test["success"]:
        conn.last_tested_at = datetime.now(timezone.utc)
        await db.flush()

    return ConnectionTestResult(**test)


@router.delete("/{connection_id}", status_code=204)
async def delete_connection(
    connection_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a connection permanently."""
    result = await db.execute(
        select(DatabaseConnection).where(
            DatabaseConnection.id == connection_id,
            DatabaseConnection.user_id == current_user.id,
        )
    )
    conn = result.scalar_one_or_none()
    if not conn:
        raise HTTPException(404, "Connection not found")
    await db.delete(conn)
