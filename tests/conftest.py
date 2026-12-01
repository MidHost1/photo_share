import os
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest")
os.environ.setdefault("ALGORITHM", "HS256")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")

from database import Base, get_db  # noqa: E402
from main import app  # noqa: E402
from models import User, UserRole  # noqa: E402
from auth import get_password_hash  # noqa: E402

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(TEST_DATABASE_URL, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_maker() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession, monkeypatch):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async def fake_upload_photo_to_cloudinary(file):
        return {
            "url": f"https://res.cloudinary.com/demo/image/upload/v1/{file.filename}",
            "public_id": f"photoshare/{file.filename}",
        }

    def fake_build_transformed_photo_url(public_id, width=None, height=None, crop=None, effect=None):
        return f"https://res.cloudinary.com/demo/image/upload/w_{width or 300},e_{effect or 'none'}/{public_id}"

    monkeypatch.setattr("routes.photos.upload_photo_to_cloudinary", fake_upload_photo_to_cloudinary)
    monkeypatch.setattr("routes.photos.build_transformed_photo_url", fake_build_transformed_photo_url)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def users_and_tokens(client: AsyncClient, db_session: AsyncSession):
    r1 = await client.post(
        "/auth/register",
        json={"username": "admin_user", "email": "admin@example.com", "password": "password123"},
    )
    assert r1.status_code == 201

    r2 = await client.post(
        "/auth/register",
        json={"username": "regular_user", "email": "user@example.com", "password": "password123"},
    )
    assert r2.status_code == 201

    mod = User(
        username="mod_user",
        email="mod@example.com",
        hashed_password=get_password_hash("password123"),
        role=UserRole.moderator,
        is_active=True,
    )
    db_session.add(mod)
    await db_session.commit()

    async def login(email: str):
        resp = await client.post(
            "/auth/token",
            data={"username": email, "password": "password123"},
        )
        assert resp.status_code == 200
        return resp.json()["access_token"]

    return {
        "admin": await login("admin@example.com"),
        "user": await login("user@example.com"),
        "moderator": await login("mod@example.com"),
    }