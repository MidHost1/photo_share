import pytest
from httpx import AsyncClient


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_comments_full_flow(client: AsyncClient, users_and_tokens: dict):
    admin_h = auth_header(users_and_tokens["admin"])
    user_h = auth_header(users_and_tokens["user"])
    mod_h = auth_header(users_and_tokens["moderator"])

    photo_res = await client.post(
        "/photos/",
        json={
            "description": "Photo for comments",
            "image_url": "https://example.com/c.jpg",
            "tags": [],
        },
        headers=admin_h,
    )
    assert photo_res.status_code == 201
    photo_id = photo_res.json()["id"]

    not_found_photo = await client.post(
        "/photos/99999/comments/",
        json={"text": "Hi"},
        headers=user_h,
    )
    assert not_found_photo.status_code == 404

    created_1 = await client.post(
        f"/photos/{photo_id}/comments/",
        json={"text": "First comment"},
        headers=user_h,
    )
    assert created_1.status_code == 201
    comment_1_id = created_1.json()["id"]

    created_2 = await client.post(
        f"/photos/{photo_id}/comments/",
        json={"text": "Second comment"},
        headers=user_h,
    )
    assert created_2.status_code == 201
    comment_2_id = created_2.json()["id"]

    listed = await client.get(f"/photos/{photo_id}/comments/")
    assert listed.status_code == 200
    assert len(listed.json()) == 2

    patch_404 = await client.patch(
        f"/photos/{photo_id}/comments/99999",
        json={"text": "Ghost"},
        headers=user_h,
    )
    assert patch_404.status_code == 404

    patch_403 = await client.patch(
        f"/photos/{photo_id}/comments/{comment_1_id}",
        json={"text": "Admin edit"},
        headers=admin_h,
    )
    assert patch_403.status_code == 403

    patch_200 = await client.patch(
        f"/photos/{photo_id}/comments/{comment_1_id}",
        json={"text": "Owner edited"},
        headers=user_h,
    )
    assert patch_200.status_code == 200
    assert patch_200.json()["text"] == "Owner edited"

    del_404 = await client.delete(
        f"/photos/{photo_id}/comments/99999",
        headers=admin_h,
    )
    assert del_404.status_code == 404

    del_403 = await client.delete(
        f"/photos/{photo_id}/comments/{comment_1_id}",
        headers=user_h,
    )
    assert del_403.status_code == 403

    del_mod = await client.delete(
        f"/photos/{photo_id}/comments/{comment_1_id}",
        headers=mod_h,
    )
    assert del_mod.status_code == 204

    del_admin = await client.delete(
        f"/photos/{photo_id}/comments/{comment_2_id}",
        headers=admin_h,
    )
    assert del_admin.status_code == 204