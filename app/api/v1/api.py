from fastapi import APIRouter
from app.api.v1.endpoints import auth, products, orders, payments, admin

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(products.router, prefix="/products", tags=["Product Catalog"])
api_router.include_router(orders.router, prefix="/orders", tags=["Order Processing"])
api_router.include_router(payments.router, prefix="/payments", tags=["Payment Gateway"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin & Analytics"])
