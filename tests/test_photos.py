import io
import pytest
from httpx import AsyncClient
from auth import create_access_token


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_list_get_photo(client: AsyncClient, users_and_tokens: dict):
    headers = auth_header(users_and_tokens["user"])

    created = await client.post(
        "/photos/",
        json={
            "description": "Sunset over Wismar",
            "image_url": "https://example.com/sunset.jpg",
            "tags": ["sea", "sunset"],
        },
        headers=headers,
    )
    assert created.status_code == 201
    photo = created.json()
    photo_id = photo["id"]
    assert photo["description"] == "Sunset over Wismar"

    listing = await client.get("/photos/?skip=0&limit=5&tag=sea", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1

    single = await client.get(f"/photos/{photo_id}", headers=headers)
    assert single.status_code == 200
    assert single.json()["id"] == photo_id

    missing = await client.get("/photos/99999", headers=headers)
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_upload_transform_and_qr_photo(client: AsyncClient, users_and_tokens: dict):
    headers = auth_header(users_and_tokens["user"])

    bad_file = await client.post(
        "/photos/upload",
        files={"file": ("note.txt", io.BytesIO(b"hello"), "text/plain")},
        data={"description": "Text file"},
        headers=headers,
    )
    assert bad_file.status_code == 400

    good_file = await client.post(
        "/photos/upload",
        files={"file": ("cat.png", io.BytesIO(b"\x89PNG\r\n\x1a\n"), "image/png")},
        data={"description": "Cute cat", "tags": "cat, cute, cat"},
        headers=headers,
    )
    assert good_file.status_code == 201
    photo_id = good_file.json()["id"]

    tr = await client.post(
        f"/photos/{photo_id}/transform",
        json={"width": 400, "height": 400, "crop": "fill", "effect": "sepia"},
        headers=headers,
    )
    assert tr.status_code == 200
    assert "w_400" in tr.json()["transformed_url"]

    qr = await client.get(f"/photos/{photo_id}/qr", headers=headers)
    assert qr.status_code == 200
    assert qr.headers["content-type"] == "image/png"

    no_tags_upload = await client.post(
        "/photos/upload",
        files={"file": ("plain.jpg", io.BytesIO(b"\xff\xd8\xff"), "image/jpeg")},
        data={"description": "Plain photo"},
        headers=headers,
    )
    assert no_tags_upload.status_code == 201


@pytest.mark.asyncio
async def test_update_and_delete_photo_permissions(client: AsyncClient, users_and_tokens: dict):
    admin_h = auth_header(users_and_tokens["admin"])
    user_h = auth_header(users_and_tokens["user"])
    mod_h = auth_header(users_and_tokens["moderator"])

    res = await client.post(
        "/photos/",
        json={"description": "Admin photo", "image_url": "https://example.com/a.jpg", "tags": []},
        headers=admin_h,
    )
    photo_id = res.json()["id"]

    assert (
        await client.put(f"/photos/{photo_id}", json={"description": "Hack"}, headers=user_h)
    ).status_code == 403
    assert (await client.delete(f"/photos/{photo_id}", headers=user_h)).status_code == 403

    upd = await client.put(
        f"/photos/{photo_id}",
        json={"description": "Updated", "tags": ["new"]},
        headers=admin_h,
    )
    assert upd.status_code == 200
    assert upd.json()["description"] == "Updated"

    assert (await client.delete(f"/photos/{photo_id}", headers=mod_h)).status_code == 204


@pytest.mark.asyncio
async def test_photo_404_and_admin_or_owner_actions(client: AsyncClient, users_and_tokens: dict):
    admin_h = auth_header(users_and_tokens["admin"])
    user_h = auth_header(users_and_tokens["user"])

    assert (await client.put("/photos/99999", json={"description": "x"}, headers=admin_h)).status_code == 404
    assert (await client.delete("/photos/99999", headers=admin_h)).status_code == 404
    assert (
        await client.post("/photos/99999/transform", json={"width": 200}, headers=admin_h)
    ).status_code == 404
    assert (await client.get("/photos/99999/qr", headers=admin_h)).status_code == 404

    too_many_tags = await client.post(
        "/photos/",
        json={
            "description": "User photo",
            "image_url": "https://example.com/u.jpg",
            "tags": ["a", "b", "c", "d", "e", "f"],
        },
        headers=user_h,
    )
    assert too_many_tags.status_code == 400

    created = await client.post(
        "/photos/",
        json={
            "description": "User photo",
            "image_url": "https://example.com/u.jpg",
            "tags": ["a", "b", "c"],
        },
        headers=user_h,
    )
    assert created.status_code == 201
    photo_id = created.json()["id"]

    upd = await client.put(f"/photos/{photo_id}", json={"description": "User updated"}, headers=user_h)
    assert upd.status_code == 200
    assert upd.json()["description"] == "User updated"

    admin_upd = await client.put(f"/photos/{photo_id}", json={"description": "Admin updated"}, headers=admin_h)
    assert admin_upd.status_code == 200

    assert (await client.delete(f"/photos/{photo_id}", headers=user_h)).status_code == 204


@pytest.mark.asyncio
async def test_auth_edge_cases_via_routes(client: AsyncClient):
    non_numeric_sub = create_access_token({"sub": "not-an-int"})
    r1 = await client.get("/photos/", headers={"Authorization": f"Bearer {non_numeric_sub}"})
    assert r1.status_code == 401

    missing_sub = create_access_token({"role": "user"})
    r2 = await client.get("/photos/", headers={"Authorization": f"Bearer {missing_sub}"})
    assert r2.status_code == 401

    ghost_id_sub = create_access_token({"sub": "999999"})
    r3 = await client.get("/photos/", headers={"Authorization": f"Bearer {ghost_id_sub}"})
    assert r3.status_code == 401
    
@pytest.mark.asyncio
async def test_photo_list_pagination_and_delete_flow(client: AsyncClient, users_and_tokens: dict):
    admin_h = auth_header(users_and_tokens["admin"])
    user_h = auth_header(users_and_tokens["user"])

    admin_photo = await client.post(
        "/photos/",
        json={
            "description": "Admin gallery shot",
            "image_url": "https://example.com/admin-shot.jpg",
            "tags": ["gallery"],
        },
        headers=admin_h,
    )
    assert admin_photo.status_code == 201
    admin_photo_id = admin_photo.json()["id"]

    forbidden_del = await client.delete(
        f"/photos/{admin_photo_id}",
        headers=user_h,
    )
    assert forbidden_del.status_code == 403

    user_photo = await client.post(
        "/photos/",
        json={
            "description": "User own shot",
            "image_url": "https://example.com/user-shot.jpg",
            "tags": ["personal"],
        },
        headers=user_h,
    )
    assert user_photo.status_code == 201
    user_photo_id = user_photo.json()["id"]

    page_res = await client.get(
        "/photos/?skip=0&limit=10",
        headers=user_h,
    )
    assert page_res.status_code == 200
    assert len(page_res.json()) >= 2

    deleted_own = await client.delete(
        f"/photos/{user_photo_id}",
        headers=user_h,
    )
    assert deleted_own.status_code == 204