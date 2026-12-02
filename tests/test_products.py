import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_and_get_product(client: AsyncClient, test_admin_user):
    # Obtain admin access token
    login_res = await client.post(
        "/api/v1/auth/login",
        data={"username": "testadmin@example.com", "password": "AdminPass123!"}
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create Product
    prod_payload = {
        "title": "Test Laptop",
        "description": "Powerful laptop",
        "price": 1200.00,
        "stock_quantity": 10,
        "category": "Electronics"
    }
    create_res = await client.post("/api/v1/products", json=prod_payload, headers=headers)
    assert create_res.status_code == 201
    prod_id = create_res.json()["id"]

    # List Products
    list_res = await client.get("/api/v1/products")
    assert list_res.status_code == 200
    products = list_res.json()
    assert len(products) >= 1
    assert any(p["id"] == prod_id for p in products)
