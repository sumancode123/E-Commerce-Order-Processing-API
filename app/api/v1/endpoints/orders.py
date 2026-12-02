from typing import List
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.order import OrderCreate, OrderResponse, OrderStatusUpdate
from app.services.order_service import OrderService
from app.api.deps import get_current_user, get_current_admin_user
from app.models.user import User

router = APIRouter()

@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_in: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    High-Throughput Order Checkout Endpoint.
    Uses pessimistic database row locking to prevent race conditions and over-selling.
    """
    return await OrderService.create_order(db, current_user.id, order_in)

@router.get("", response_model=List[OrderResponse])
async def get_my_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves order history for the authenticated customer."""
    return await OrderService.get_user_orders(db, current_user.id, skip=skip, limit=limit)

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order_details(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves specific order details."""
    return await OrderService.get_order_by_id(db, order_id, user_id=current_user.id)

@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: int,
    status_in: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin_user)
):
    """Updates order fulfillment status (Admin Only). Restores stock if status is CANCELLED."""
    return await OrderService.update_order_status(db, order_id, status_in)
