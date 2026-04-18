"""
Integration tests for the full query flow.
Requires a running Postgres + Redis (use docker-compose up -d).
Set TEST_DATABASE_URL in .env.test or environment.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth_headers(client):
    """Register + login a test user, return auth headers."""
    await client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "password": "TestPass123!",
        "role": "editor",
    })
    resp = await client.post("/api/v1/auth/login", json={
        "email": "test@example.com",
        "password": "TestPass123!",
    })
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_and_login(client):
    resp = await client.post("/api/v1/auth/register", json={
        "email": "newuser@example.com",
        "password": "Password123!",
        "role": "viewer",
    })
    assert resp.status_code == 201

    login = await client.post("/api/v1/auth/login", json={
        "email": "newuser@example.com",
        "password": "Password123!",
    })
    assert login.status_code == 200
    assert "access_token" in login.json()


@pytest.mark.asyncio
async def test_me_requires_auth(client):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_authenticated(client, auth_headers):
    resp = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_viewer_cannot_confirm(client):
    """Viewers can generate but not confirm write queries."""
    await client.post("/api/v1/auth/register", json={
        "email": "viewer@example.com",
        "password": "ViewOnly123!",
        "role": "viewer",
    })
    login = await client.post("/api/v1/auth/login", json={
        "email": "viewer@example.com",
        "password": "ViewOnly123!",
    })
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    resp = await client.post(
        "/api/v1/query/confirm",
        json={"pending_query_id": "fake-id"},
        headers=headers,
    )
    assert resp.status_code == 403
