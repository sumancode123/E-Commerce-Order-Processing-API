import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_user_signup(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "newuser@example.com",
            "full_name": "New User",
            "password": "Password123!",
            "role": "CUSTOMER"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["role"] == "CUSTOMER"
    assert "id" in data

@pytest.mark.asyncio
async def test_user_login(client: AsyncClient, test_customer_user):
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "testcustomer@example.com",
            "password": "CustomerPass123!"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_invalid_login(client: AsyncClient, test_customer_user):
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "testcustomer@example.com",
            "password": "WrongPassword!"
        }
    )
    assert response.status_code == 401
