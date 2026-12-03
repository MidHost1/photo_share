import pytest

pytestmark = pytest.mark.asyncio


def h(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def get_id(client, token) -> int:
    r = await client.get("/users/me", headers=h(token))
    return r.json()["id"]


async def test_me(client, users_and_tokens):
    r = await client.get("/users/me", headers=h(users_and_tokens["user"]))
    assert r.status_code == 200
    assert r.json()["username"] == "regular_user"


async def test_public_profile_and_404(client, users_and_tokens):
    t = users_and_tokens["user"]
    await client.post(
        "/photos/",
        json={"description": "x", "image_url": "https://example.com/a.jpg", "tags": []},
        headers=h(t),
    )
    r = await client.get("/users/regular_user", headers=h(t))
    assert r.status_code == 200
    assert r.json()["photos_count"] == 1
    assert "email" not in r.json()

    r = await client.get("/users/nobody", headers=h(t))
    assert r.status_code == 404


async def test_edit_me_free_username(client, users_and_tokens):
    t = users_and_tokens["user"]
    r = await client.put("/users/me", json={"username": "new_name"}, headers=h(t))
    assert r.status_code == 200
    assert r.json()["username"] == "new_name"


async def test_edit_me_taken_username_and_email(client, users_and_tokens):
    t = users_and_tokens["user"]
    r = await client.put("/users/me", json={"username": "admin_user"}, headers=h(t))
    assert r.status_code == 400
    r = await client.put("/users/me", json={"email": "admin@example.com"}, headers=h(t))
    assert r.status_code == 400


async def test_edit_me_own_values_and_empty_body(client, users_and_tokens):
    t = users_and_tokens["user"]
    r = await client.put(
        "/users/me",
        json={"username": "regular_user", "email": "user@example.com"},
        headers=h(t),
    )
    assert r.status_code == 200
    r = await client.put("/users/me", json={}, headers=h(t))
    assert r.status_code == 200


async def test_ban_by_admin_and_old_token_rejected(client, users_and_tokens):
    user_id = await get_id(client, users_and_tokens["user"])

    r = await client.patch(f"/users/{user_id}/ban", headers=h(users_and_tokens["admin"]))
    assert r.status_code == 200
    assert r.json()["is_active"] is False

    r = await client.get("/photos/", headers=h(users_and_tokens["user"]))
    assert r.status_code == 403

    r = await client.post(
        "/auth/token", data={"username": "user@example.com", "password": "password123"}
    )
    assert r.status_code == 403


async def test_ban_forbidden_for_non_admin(client, users_and_tokens):
    user_id = await get_id(client, users_and_tokens["user"])
    for role in ("user", "moderator"):
        r = await client.patch(f"/users/{user_id}/ban", headers=h(users_and_tokens[role]))
        assert r.status_code == 403


async def test_ban_404_and_self_ban(client, users_and_tokens):
    admin = users_and_tokens["admin"]
    r = await client.patch("/users/99999/ban", headers=h(admin))
    assert r.status_code == 404

    admin_id = await get_id(client, admin)
    r = await client.patch(f"/users/{admin_id}/ban", headers=h(admin))
    assert r.status_code == 400