# NL-SQL — Natural Language Database Interface

A production-ready web application that lets users query their PostgreSQL database using plain English. Powered by Claude (Anthropic), built with FastAPI + Next.js.

---

## Features

- **Natural Language → SQL** via Claude API
- **Safety validator** — AST-based, blocks DROP/TRUNCATE/DELETE without WHERE/UPDATE without WHERE
- **Preview before execute** — see affected rows before committing
- **Confirmation flow** — explicit approve/cancel before any execution
- **Role-based access** — Admin / Editor / Viewer
- **Audit logging** — every query generation and execution logged
- **Rate limiting** — per-user sliding window via Redis
- **Schema caching** — DB schema cached in Redis, injected into every LLM prompt

---

## Quick Start

### 1. Clone and configure

```bash
git clone <your-repo-url>
cd nl-sql
cp .env.example .env
```

Edit `.env` and fill in:
- `ANTHROPIC_API_KEY` — get from https://console.anthropic.com
- `JWT_SECRET` — run `openssl rand -hex 32` and paste the output

### 2. Start the backend

```bash
# Start Postgres + Redis + API server
docker compose up -d

# Or run the API locally (requires Postgres + Redis running)
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

The API will be available at: http://localhost:8000
Swagger docs: http://localhost:8000/docs

### 3. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at: http://localhost:3000

---

## Project Structure

```
nl-sql/
├── app/                        # FastAPI backend
│   ├── main.py                 # App entrypoint
│   ├── config.py               # Settings (pydantic-settings)
│   ├── api/v1/routes/
│   │   ├── auth.py             # Login, register, /me
│   │   ├── queries.py          # generate, confirm, cancel, history
│   │   └── admin.py            # Users, stats, schema cache
│   ├── services/
│   │   ├── nl_to_sql.py        # LLM prompt → SQL
│   │   ├── sql_safety.py       # AST-based safety validator
│   │   ├── query_executor.py   # Preview + staged execution
│   │   ├── schema_inspector.py # DB schema → LLM-friendly string
│   │   └── audit_logger.py     # Append-only audit log
│   ├── models/                 # SQLAlchemy models
│   ├── schemas/                # Pydantic request/response models
│   └── core/
│       ├── security.py         # JWT, RBAC, password hashing
│       ├── rate_limiter.py     # Redis sliding window
│       ├── prompts.py          # LLM prompt templates
│       └── exceptions.py       # Custom HTTP exceptions
│
├── frontend/                   # Next.js 14 frontend
│   └── src/
│       ├── app/
│       │   ├── page.tsx        # Main query interface
│       │   ├── history/        # Query history
│       │   ├── admin/          # Admin dashboard
│       │   ├── login/          # Login page
│       │   └── register/       # Register page
│       ├── components/
│       │   ├── Navbar.tsx
│       │   ├── SqlBlock.tsx    # Syntax-highlighted SQL display
│       │   └── PreviewTable.tsx
│       ├── hooks/useAuth.tsx   # Auth context
│       └── lib/api.ts          # Typed API client
│
└── tests/
    ├── unit/
    │   ├── test_safety_validator.py
    │   └── test_nl_to_sql.py
    └── integration/
        └── test_query_flow.py
```

---

## API Endpoints

| Method | Endpoint | Role | Description |
|--------|----------|------|-------------|
| POST | `/api/v1/auth/register` | Public | Create account |
| POST | `/api/v1/auth/login` | Public | Get JWT tokens |
| GET  | `/api/v1/auth/me` | Any | Current user info |
| POST | `/api/v1/query/generate` | Any | NL → SQL + preview |
| POST | `/api/v1/query/confirm` | Admin/Editor | Execute staged query |
| DELETE | `/api/v1/query/cancel/{id}` | Any | Cancel staged query |
| GET  | `/api/v1/query/history` | Any | Query history |
| GET  | `/api/v1/admin/stats` | Admin | System statistics |
| GET  | `/api/v1/admin/users` | Admin | All users |
| POST | `/api/v1/admin/schema/invalidate` | Admin | Refresh schema cache |

---

## Role Permissions

| Operation | Admin | Editor | Viewer |
|-----------|-------|--------|--------|
| SELECT    | ✓     | ✓      | ✓      |
| INSERT    | ✓     | ✓      | ✗      |
| UPDATE    | ✓     | ✓      | ✗      |
| DELETE    | ✓     | ✗      | ✗      |
| Admin dashboard | ✓ | ✗  | ✗      |

---

## Running Tests

```bash
# Unit tests only (no DB required)
pytest tests/unit/ -v

# All tests (requires docker compose up -d)
pytest -v
```

---

## Deployment (Railway)

1. Push the repo to GitHub
2. Create a new project on https://railway.app
3. Add services: GitHub repo (API), Postgres, Redis
4. Set environment variables in Railway dashboard
5. Deploy — Railway auto-detects the Dockerfile

For the frontend, deploy to https://vercel.com — connect your GitHub repo and set `NEXT_PUBLIC_API_URL` to your Railway API URL.

---

## Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | Postgres async URL | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis URL | `redis://localhost:6379` |
| `ANTHROPIC_API_KEY` | Anthropic API key | `sk-ant-...` |
| `JWT_SECRET` | Secret for JWT signing | `openssl rand -hex 32` |
| `ENVIRONMENT` | `development` or `production` | `development` |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) | `http://localhost:3000` |

---

## Safety Rules

The SQL safety validator (`app/services/sql_safety.py`) blocks:

- `DROP` statements (tables, databases, schemas)
- `TRUNCATE` statements
- `ALTER TABLE` statements
- `DELETE` without a `WHERE` clause
- `UPDATE` without a `WHERE` clause
- Dangerous PostgreSQL functions (`pg_read_file`, `lo_import`, `dblink`, etc.)
- Queries with more than 3 levels of subquery nesting

All validations use `sqlglot` AST parsing — not regex.

---

## Roadmap

- [ ] Multi-tenant database connections (user-provided connection strings)
- [ ] Fine-tuned model for domain-specific SQL
- [ ] Saved query library
- [ ] Slack / Teams integration
- [ ] Scheduled queries
- [ ] Query result export (CSV, JSON)
- [ ] Stripe billing integration
