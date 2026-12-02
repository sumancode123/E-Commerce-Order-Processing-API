import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_order_creation_and_stock_deduction(client: AsyncClient, test_admin_user, test_customer_user):
    # 1. Admin creates product with 5 in stock
    admin_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "testadmin@example.com", "password": "AdminPass123!"}
    )
    admin_token = admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    prod_res = await client.post(
        "/api/v1/products",
        json={
            "title": "Limited Edition Sneaker",
            "price": 150.00,
            "stock_quantity": 5,
            "category": "Apparel"
        },
        headers=admin_headers
    )
    product_id = prod_res.json()["id"]

    # 2. Customer logs in and places order for 2 sneakers
    cust_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "testcustomer@example.com", "password": "CustomerPass123!"}
    )
    cust_token = cust_login.json()["access_token"]
    cust_headers = {"Authorization": f"Bearer {cust_token}"}

    order_payload = {
        "shipping_address": "123 Tech Park, Silicon Valley, CA",
        "items": [
            {"product_id": product_id, "quantity": 2}
        ]
    }
    order_res = await client.post("/api/v1/orders", json=order_payload, headers=cust_headers)
    assert order_res.status_code == 201
    order_data = order_res.json()
    assert order_data["total_amount"] == 300.00
    assert order_data["status"] == "PENDING"

    # 3. Verify Product stock is reduced from 5 to 3
    get_prod_res = await client.get(f"/api/v1/products/{product_id}")
    assert get_prod_res.json()["stock_quantity"] == 3
