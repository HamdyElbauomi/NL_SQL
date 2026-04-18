"""
Manages connections to USER-PROVIDED databases.
Each user connects their own Postgres DB — we never store plaintext credentials.
"""
import asyncpg
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text
from app.services.encryption import decrypt
from app.core.exceptions import PermissionDenied
from fastapi import HTTPException


def _make_async_url(url: str) -> str:
    """Convert postgresql:// to postgresql+asyncpg:// for SQLAlchemy."""
    url = url.replace("postgresql://", "postgresql+asyncpg://")
    url = url.replace("postgres://", "postgresql+asyncpg://")
    return url


async def test_connection(connection_url: str) -> dict:
    """
    Test a raw connection URL. Returns success + table count.
    Used when user first adds a connection.
    """
    try:
        async_url = _make_async_url(connection_url)
        engine = create_async_engine(async_url, connect_args={"timeout": 5})
        async with engine.connect() as conn:
            result = await conn.execute(text("""
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = 'public'
            """))
            count = result.scalar()
        await engine.dispose()
        return {"success": True, "message": "Connection successful", "tables_found": count}
    except Exception as e:
        return {"success": False, "message": f"Connection failed: {str(e)[:200]}", "tables_found": 0}


async def get_user_schema(encrypted_url: str, schema_name: str = "public") -> str:
    """
    Fetch schema from the user's database and return LLM-friendly string.
    Result is NOT cached here — caller handles caching.
    """
    connection_url = decrypt(encrypted_url)
    async_url = _make_async_url(connection_url)

    try:
        engine = create_async_engine(async_url, connect_args={"timeout": 10})
        async with engine.connect() as conn:
            result = await conn.execute(text("""
                SELECT
                    c.table_name,
                    c.column_name,
                    c.data_type,
                    c.is_nullable,
                    tc.constraint_type
                FROM information_schema.columns c
                LEFT JOIN information_schema.key_column_usage kcu
                    ON c.column_name = kcu.column_name
                    AND c.table_name = kcu.table_name
                    AND c.table_schema = kcu.table_schema
                LEFT JOIN information_schema.table_constraints tc
                    ON kcu.constraint_name = tc.constraint_name
                    AND tc.table_schema = c.table_schema
                WHERE c.table_schema = :schema
                ORDER BY c.table_name, c.ordinal_position
            """), {"schema": schema_name})
            rows = result.fetchall()
        await engine.dispose()
    except Exception as e:
        raise HTTPException(502, f"Could not read schema from your database: {str(e)[:200]}")

    if not rows:
        raise HTTPException(422, f"No tables found in schema '{schema_name}'. Check your schema name.")

    return _format_schema(rows)


async def execute_on_user_db(encrypted_url: str, sql: str, readonly: bool = True) -> dict:
    """
    Execute SQL on the user's database.
    readonly=True  → uses a read-only transaction (safe for SELECT preview)
    readonly=False → executes for real (only after user confirmation)
    """
    connection_url = decrypt(encrypted_url)
    async_url = _make_async_url(connection_url)

    try:
        engine = create_async_engine(async_url, connect_args={"timeout": 15})
        async with engine.connect() as conn:
            if readonly:
                # Wrap in a transaction we immediately roll back — safe preview
                await conn.execute(text("BEGIN"))
                try:
                    result = await conn.execute(text(sql))
                    if result.returns_rows:
                        keys = list(result.keys())
                        rows = [dict(zip(keys, row)) for row in result.fetchmany(50)]
                    else:
                        rows = []
                    row_count = len(rows)
                finally:
                    await conn.execute(text("ROLLBACK"))
            else:
                # Real execution with commit
                result = await conn.execute(text(sql))
                await conn.commit()
                rows = []
                row_count = result.rowcount if result.rowcount >= 0 else 0

        await engine.dispose()
        return {"rows": rows, "count": row_count}

    except Exception as e:
        raise HTTPException(422, f"Query execution failed: {str(e)[:300]}")


def _format_schema(rows) -> str:
    tables: dict = {}
    for row in rows:
        table = row.table_name
        col = row.column_name
        dtype = row.data_type.replace("character varying", "varchar").replace("timestamp with time zone", "timestamp")
        flags = []
        if row.constraint_type == "PRIMARY KEY":
            flags.append("PK")
        elif row.constraint_type == "FOREIGN KEY":
            flags.append("FK")
        if row.is_nullable == "NO" and "PK" not in flags:
            flags.append("NOT NULL")
        col_def = f"{col}:{dtype}{'[' + ','.join(flags) + ']' if flags else ''}"
        tables.setdefault(table, []).append(col_def)
    return "\n".join(f"{t}({', '.join(cols)})" for t, cols in tables.items())
