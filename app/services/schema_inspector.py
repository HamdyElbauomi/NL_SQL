import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.db.redis import get_redis

SCHEMA_CACHE_TTL = 1800  # 30 minutes
SCHEMA_CACHE_KEY = "db:schema:public"


class SchemaInspector:

    async def get_schema_string(self, db: AsyncSession) -> str:
        redis = await get_redis()

        cached = await redis.get(SCHEMA_CACHE_KEY)
        if cached:
            return cached

        schema_str = await self._fetch_from_db(db)
        await redis.setex(SCHEMA_CACHE_KEY, SCHEMA_CACHE_TTL, schema_str)
        return schema_str

    async def _fetch_from_db(self, db: AsyncSession) -> str:
        query = text("""
            SELECT
                c.table_name,
                c.column_name,
                c.data_type,
                c.is_nullable,
                c.column_default,
                tc.constraint_type
            FROM information_schema.columns c
            LEFT JOIN information_schema.key_column_usage kcu
                ON c.column_name = kcu.column_name
                AND c.table_name = kcu.table_name
                AND c.table_schema = kcu.table_schema
            LEFT JOIN information_schema.table_constraints tc
                ON kcu.constraint_name = tc.constraint_name
                AND tc.table_schema = c.table_schema
            WHERE c.table_schema = 'public'
            ORDER BY c.table_name, c.ordinal_position;
        """)
        result = await db.execute(query)
        rows = result.fetchall()
        return self._format_for_llm(rows)

    def _format_for_llm(self, rows) -> str:
        """
        Produces a compact, token-efficient schema string:
        users(id:uuid[PK], email:varchar[NOT NULL], role:varchar, created_at:timestamp)
        query_logs(id:uuid[PK], user_id:uuid[FK], nl_input:text[NOT NULL], ...)
        """
        tables: dict[str, list[str]] = {}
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
            col_def = f"{col}:{dtype}"
            if flags:
                col_def += f"[{','.join(flags)}]"
            tables.setdefault(table, []).append(col_def)

        return "\n".join(
            f"{table}({', '.join(cols)})"
            for table, cols in tables.items()
        )

    async def invalidate_cache(self):
        redis = await get_redis()
        await redis.delete(SCHEMA_CACHE_KEY)
