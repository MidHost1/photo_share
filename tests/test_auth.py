import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import User


@pytest.mark.asyncio
async def test_root(client: AsyncClient):
    res = await client.get("/")
    assert res.status_code == 200
    assert "PhotoShare API" in res.json()["message"]


@pytest.mark.asyncio
async def test_register_first_admin_and_second_user(client: AsyncClient):
    r1 = await client.post(
        "/auth/register",
        json={"username": "first", "email": "first@example.com", "password": "secret123"},
    )
    assert r1.status_code == 201
    assert r1.json()["role"] == "admin"

    r2 = await client.post(
        "/auth/register",
        json={"username": "second", "email": "second@example.com", "password": "secret123"},
    )
    assert r2.status_code == 201
    assert r2.json()["role"] == "user"


@pytest.mark.asyncio
async def test_register_duplicates(client: AsyncClient):
    payload = {"username": "dup", "email": "dup@example.com", "password": "secret123"}
    assert (await client.post("/auth/register", json=payload)).status_code == 201

    res_email = await client.post(
        "/auth/register",
        json={"username": "other", "email": "dup@example.com", "password": "secret123"},
    )
    assert res_email.status_code == 400

    res_user = await client.post(
        "/auth/register",
        json={"username": "dup", "email": "other@example.com", "password": "secret123"},
    )
    assert res_user.status_code == 400


@pytest.mark.asyncio
async def test_login_invalid_and_inactive_user(client: AsyncClient, db_session: AsyncSession):
    await client.post(
        "/auth/register",
        json={"username": "banned", "email": "banned@example.com", "password": "secret123"},
    )

    bad = await client.post("/auth/token", data={"username": "banned@example.com", "password": "wrong"})
    assert bad.status_code == 401

    result = await db_session.execute(select(User).where(User.email == "banned@example.com"))
    user = result.scalar_one()
    user.is_active = False
    await db_session.commit()

    deactivated = await client.post(
        "/auth/token", data={"username": "banned@example.com", "password": "secret123"}
    )
    assert deactivated.status_code == 403


@pytest.mark.asyncio
async def test_protected_endpoint_unauthorized_and_invalid_token(client: AsyncClient):
    no_token = await client.get("/photos/")
    assert no_token.status_code == 401

    bad_token = await client.get("/photos/", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad_token.status_code == 401
    
@pytest.mark.asyncio
async def test_login_success_and_me_flow(client: AsyncClient):
    register_res = await client.post(
        "/auth/register",
        json={
            "username": "active_member",
            "email": "member@example.com",
            "password": "secret123",
        },
    )
    assert register_res.status_code in (200, 201)

    login_res = await client.post(
        "/auth/token",
        data={"username": "member@example.com", "password": "secret123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    assert token

    me_res = await client.get(
        "/photos/",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200