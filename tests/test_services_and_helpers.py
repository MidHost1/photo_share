import io
from datetime import timedelta
import pytest
from fastapi import HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from auth import create_access_token, get_current_user, require_role
from crud import get_or_create_tags, prepare_photo_tags
from models import User, UserRole
from services.cloudinary_service import (
    build_transformed_photo_url,
    init_cloudinary,
    upload_and_transform_photo,
    upload_photo_to_cloudinary,
)
from services.qr_service import generate_qr_code, generate_qr_png


@pytest.mark.asyncio
async def test_cloudinary_service_functions(monkeypatch):
    init_cloudinary("demo_cloud", "demo_key", "demo_secret")

    def fake_upload(file_obj, folder="photoshare", resource_type=None):
        return {
            "public_id": f"{folder}/sample_id",
            "secure_url": "https://res.cloudinary.com/demo/image/upload/sample_id.jpg",
        }

    monkeypatch.setattr("cloudinary.uploader.upload", fake_upload)

    public_id, transformed = upload_and_transform_photo(io.BytesIO(b"img"), folder="custom")
    assert public_id == "custom/sample_id"
    assert "sample_id" in transformed

    upload_file = UploadFile(filename="pic.png", file=io.BytesIO(b"pngbytes"))
    uploaded = await upload_photo_to_cloudinary(upload_file, folder="uploads")
    assert uploaded["public_id"] == "uploads/sample_id"
    assert uploaded["url"].startswith("https://")

    url_full = build_transformed_photo_url(
        "uploads/sample_id", width=500, height=300, crop="fill", effect="grayscale"
    )
    assert "w_500" in url_full
    assert "h_300" in url_full
    assert "e_grayscale" in url_full

    url_plain = build_transformed_photo_url("uploads/sample_id")
    assert "uploads/sample_id" in url_plain


def test_qr_service_functions():
    buf1 = generate_qr_code("https://example.com/photo/1")
    assert buf1.read()[:4] == b"\x89PNG"

    buf2 = generate_qr_png("https://example.com/photo/2")
    assert buf2.read()[:4] == b"\x89PNG"


@pytest.mark.asyncio
async def test_crud_tags_helpers(db_session: AsyncSession):
    empty = await prepare_photo_tags(db_session, None)
    assert empty == []

    first_batch = await prepare_photo_tags(db_session, ["Sea", "  sun  "])
    assert len(first_batch) == 2

    second_batch = await prepare_photo_tags(db_session, ["sea", "night"])
    assert len(second_batch) == 2

    with pytest.raises(HTTPException) as exc_info:
        await get_or_create_tags(db_session, ["t1", "t2", "t3", "t4", "t5", "t6"])
    assert exc_info.value.status_code == 400


@pytest.mark.asyncio
async def test_auth_module_helpers(db_session: AsyncSession):
    user = User(
        username="helper_user",
        email="helper@example.com",
        hashed_password="hashed_value",
        role=UserRole.user,
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    token = create_access_token({"sub": user.email}, expires_delta=timedelta(minutes=5))
    resolved = await get_current_user(token=token, db=db_session)
    assert resolved.email == "helper@example.com"

    token_no_sub = create_access_token({"role": "user"})
    with pytest.raises(HTTPException) as exc_no_sub:
        await get_current_user(token=token_no_sub, db=db_session)
    assert exc_no_sub.value.status_code == 401

    with pytest.raises(HTTPException) as exc_bad_jwt:
        await get_current_user(token="not.a.valid.token", db=db_session)
    assert exc_bad_jwt.value.status_code == 401

    token_missing_user = create_access_token({"sub": "nobody@example.com"})
    with pytest.raises(HTTPException) as exc_missing:
        await get_current_user(token=token_missing_user, db=db_session)
    assert exc_missing.value.status_code == 401

    admin_checker = require_role(UserRole.admin)
    with pytest.raises(HTTPException) as exc_role:
        await admin_checker(current_user=user)
    assert exc_role.value.status_code == 403

    user_checker = require_role(UserRole.user, UserRole.admin)
    allowed_user = await user_checker(current_user=user)
    assert allowed_user.id == user.id

    user.is_active = False
    await db_session.commit()
    with pytest.raises(HTTPException) as exc_inactive:
        await get_current_user(token=token, db=db_session)
    assert exc_inactive.value.status_code == 403