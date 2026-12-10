from httpx import AsyncClient 

async def test_register_and_successful_login(client: AsyncClient):
    register_response = await client.post(
        "/auth/register",
        json={
            "family_name": "Doe",
            "name": "John",
            "email": "john@email.com",
            "password": "test-password",
        },
    )
    
    assert register_response.status_code == 201
    data = register_response.json()
    
    assert data["email"] == "john@email.com"
    assert "password" not in data # do not expose password in response
    
    login_response = await client.post(
        "/auth/login",
        data={
            "username": "john@email.com",
            "password": "test-password",
        },
    )
    
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    
    resp_me = await client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    
    assert resp_me.status_code == 200
    assert resp_me.json()["name"] == "John" 
    

async def test_login_with_invalid_password(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={
            "family_name": "Family B",
            "name": "Test User",
            "email": "invalid-password@example.com",
            "password": "valid-password",
        },
    )
    
    response = await client.post(
        "/auth/login",
        data={
            "username": "invalid-password@example.com",
            "password": "wrong-password",
        },
    )
    
    assert response.status_code == 401

async def test_protected_route_rejects_missing_token(client: AsyncClient):
    response = await client.get("/releases")
    assert response.status_code == 401


async def test_protected_route_accepts_access_token_cookie(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={
            "family_name": "Cookie Family",
            "name": "Cookie User",
            "email": "cookie@example.com",
            "password": "test-password",
        },
    )
    login_response = await client.post(
        "/auth/login",
        data={
            "username": "cookie@example.com",
            "password": "test-password",
        },
    )
    token = login_response.json()["access_token"]
    client.cookies.set("access_token", token)

    response = await client.get(
        "/auth/me",
    )

    assert response.status_code == 200
    assert response.json()["email"] == "cookie@example.com"


async def test_logout_clears_access_token_cookie(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={
            "family_name": "Logout Family",
            "name": "Logout User",
            "email": "logout@example.com",
            "password": "test-password",
        },
    )
    login_response = await client.post(
        "/auth/login",
        data={
            "username": "logout@example.com",
            "password": "test-password",
        },
    )
    token = login_response.json()["access_token"]
    response = await client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {"detail": "Successfully logged out"}
    set_cookie = response.headers["set-cookie"].lower()
    assert "access_token=" in set_cookie
    assert "max-age=0" in set_cookie or "expires=" in set_cookie

    revoked_token_response = await client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert revoked_token_response.status_code == 401