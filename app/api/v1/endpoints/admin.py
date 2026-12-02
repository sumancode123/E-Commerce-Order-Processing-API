from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from app.core.database import get_db
from app.models.user import User, UserRole
from app.models.product import Product
from app.models.order import Order, OrderStatus
from app.api.deps import get_current_admin_user

router = APIRouter()

@router.get("/metrics")
async def get_dashboard_metrics(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin_user)
):
    """
    Admin Dashboard Analytics endpoint.
    Aggregates key revenue figures, total sales, user count, and inventory metrics.
    """
    total_users_query = select(func.count(User.id)).where(User.role == UserRole.CUSTOMER)
    total_users_res = await db.execute(total_users_query)
    total_users = total_users_res.scalar() or 0

    total_products_query = select(func.count(Product.id)).where(Product.is_active == True)
    total_products_res = await db.execute(total_products_query)
    total_products = total_products_res.scalar() or 0

    total_orders_query = select(func.count(Order.id))
    total_orders_res = await db.execute(total_orders_query)
    total_orders = total_orders_res.scalar() or 0

    revenue_query = select(func.sum(Order.total_amount)).where(Order.status != OrderStatus.CANCELLED)
    revenue_res = await db.execute(revenue_query)
    total_revenue = revenue_res.scalar() or 0.0

    return {
        "metrics": {
            "total_customers": total_users,
            "total_products": total_products,
            "total_orders": total_orders,
            "total_revenue": round(total_revenue, 2)
        }
    }
