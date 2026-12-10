from httpx import AsyncClient


async def _create_user_and_token(
    client: AsyncClient,
    family_name: str,
    email: str,
) -> str:
    register_response = await client.post(
        "/auth/register",
        json={
            "family_name": family_name,
            "email": email,
            "name": "Test User",
            "password": "test-password",
        },
    )
    assert register_response.status_code == 201

    login_response = await client.post(
        "/auth/login",
        data={
            "username": email,
            "password": "test-password",
        },
    )
    assert login_response.status_code == 200
    return login_response.json()["access_token"]


async def test_release_flow_and_monthly_summary(client: AsyncClient):
    token = await _create_user_and_token(
        client,
        "Family A",
        "family-a@example.com",
    )
    headers = {"Authorization": f"Bearer {token}"}

    income_category_response = await client.post(
        "/categories",
        json={"name": "Salary", "type": "income"},
        headers=headers,
    )
    expense_category_response = await client.post(
        "/categories",
        json={"name": "Groceries", "type": "expense"},
        headers=headers,
    )
    assert income_category_response.status_code == 201
    assert expense_category_response.status_code == 201

    income_release_response = await client.post(
        "/releases",
        json={
            "category_id": income_category_response.json()["id"],
            "description": "Monthly salary",
            "value": "5000.00",
            "release_date": "2026-12-05",
        },
        headers=headers,
    )
    expense_release_response = await client.post(
        "/releases",
        json={
            "category_id": expense_category_response.json()["id"],
            "description": "Weekly groceries",
            "value": "450.50",
            "release_date": "2026-12-08",
        },
        headers=headers,
    )
    assert income_release_response.status_code == 201
    assert expense_release_response.status_code == 201

    summary_response = await client.get(
        "/releases/summary?year=2026&month=12",
        headers=headers,
    )
    assert summary_response.status_code == 200
    summary = summary_response.json()
    assert summary["total_income"] == "5000.00"
    assert summary["total_expense"] == "450.50"
    assert summary["balance"] == "4549.50"


async def test_releases_are_isolated_between_families(client: AsyncClient):
    token_a = await _create_user_and_token(
        client,
        "Family A",
        "family-a2@example.com",
    )
    token_b = await _create_user_and_token(
        client,
        "Family B",
        "family-b2@example.com",
    )
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    category_response = await client.post(
        "/categories",
        json={"name": "Rent", "type": "expense"},
        headers=headers_a,
    )
    assert category_response.status_code == 201
    category_id = category_response.json()["id"]

    release_response = await client.post(
        "/releases",
        json={
            "category_id": category_id,
            "description": "December rent",
            "value": "1800.00",
            "release_date": "2026-12-01",
        },
        headers=headers_a,
    )
    assert release_response.status_code == 201
    release_id = release_response.json()["id"]

    assert (
        await client.get(f"/releases/{release_id}", headers=headers_b)
    ).status_code == 404
    assert (
        await client.patch(
            f"/releases/{release_id}",
            json={"value": "1.00"},
            headers=headers_b,
        )
    ).status_code == 404
    assert (
        await client.delete(f"/releases/{release_id}", headers=headers_b)
    ).status_code == 404

    cross_family_release_response = await client.post(
        "/releases",
        json={
            "category_id": category_id,
            "description": "Unauthorized expense",
            "value": "100.00",
            "release_date": "2026-12-08",
        },
        headers=headers_b,
    )
    assert cross_family_release_response.status_code == 404
