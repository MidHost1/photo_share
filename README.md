# PhotoShare API

Backend REST API for the **PhotoShare** service built with **FastAPI**, asynchronous **SQLAlchemy**, and **PostgreSQL**. Supports user registration and JWT authentication with role-based access control, photo upload and transformations via **Cloudinary**, QR code generation, tagging, and comments.

## Tech Stack

* **Framework:** FastAPI
* **Database & ORM:** PostgreSQL, SQLAlchemy (Async), Alembic
* **Auth & Security:** JWT (`python-jose`), password hashing (`passlib` / `bcrypt`), OAuth2 / Bearer
* **Media & QR:** Cloudinary, Pillow, qrcode
* **Containerization:** Docker, Docker Compose
* **Testing:** pytest, pytest-asyncio, pytest-cov, httpx, aiosqlite

## Project Structure

```text
photo_share/
├── alembic/
├── routes/
│   ├── auth.py
│   ├── comments.py
│   └── photos.py
├── services/
│   ├── cloudinary_service.py
│   └── qr_service.py
├── tests/
├── auth.py
├── crud.py
├── database.py
├── main.py
├── models.py
└── schemas.py
```

## Quick Start

### 1. Environment Variables

Copy `.env.example` to `.env` and fill in your credentials (`DATABASE_URL`, `SECRET_KEY`, `ALGORITHM`, Cloudinary keys, etc.):

```bash
cp .env.example .env
```

### 2. Run with Docker Compose

```bash
docker compose up --build
```

### 3. Local Setup (Poetry)

```bash
poetry install
poetry run alembic upgrade head
poetry run uvicorn main:app --reload
```

Interactive Swagger docs will be available at 'http://localhost:8000/docs' or 'http://127.0.0.1:8000/docs'

## Testing & Coverage

Run the test suite with coverage report:

```bash
poetry run pytest --cov=. --cov-report=term-missing
```

Current test coverage reaches **99%**.

## Live Deployment

The application is deployed and running on **Fly.io**:

- **Base URL:** https://photo-share-midhost.fly.dev
- **Interactive API Docs (Swagger):** https://photo-share-midhost.fly.dev/docs
