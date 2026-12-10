from httpx import AsyncClient


async def test_cors_and_security_headers(client: AsyncClient):
    response = await client.get(
        "/auth/me",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 401
    assert (
        response.headers.get("access-control-allow-origin")
        == "http://localhost:5173"
    )
    assert response.headers.get("access-control-allow-credentials") == "true"
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("cache-control") == "no-store"
    assert (
        response.headers.get("content-security-policy")
        == "default-src 'none'; frame-ancestors 'none'"
    )
    assert (
        response.headers.get("referrer-policy")
        == "strict-origin-when-cross-origin"
    )
    assert (
        response.headers.get("permissions-policy")
        == "geolocation=(), microphone=(), camera=()"
    )


async def test_hsts_header_is_added_in_production(
    client: AsyncClient,
    monkeypatch,
):
    monkeypatch.setattr("src.main.ENVIRONMENT", "production")

    response = await client.get("/auth/me")

    assert response.headers.get("strict-transport-security") == (
        "max-age=86400; includeSubDomains;"
    )
