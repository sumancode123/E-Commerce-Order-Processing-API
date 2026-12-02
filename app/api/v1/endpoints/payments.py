import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.order_service import OrderService
from app.models.order import OrderStatus
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()

class ProcessPaymentRequest(BaseModel):
    order_id: int
    card_number: str = "4242424242424242"
    cvv: str = "123"

class PaymentWebhookNotification(BaseModel):
    order_id: int
    payment_reference: str
    status: str  # "SUCCESS" or "FAILED"

@router.post("/process", status_code=status.HTTP_200_OK)
async def process_mock_payment(
    payment_in: ProcessPaymentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Simulates payment gateway transaction processing.
    Updates order state from PENDING -> PAID upon successful verification.
    """
    order = await OrderService.get_order_by_id(db, payment_in.order_id, user_id=current_user.id)

    if order.status != OrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Order status is currently {order.status.value}, cannot process payment."
        )

    # Generate payment reference code
    pay_ref = f"PAY-{uuid.uuid4().hex[:12].upper()}"
    order.payment_reference = pay_ref
    order.status = OrderStatus.PAID

    await db.commit()
    await db.refresh(order)

    return {
        "status": "SUCCESS",
        "message": "Payment processed successfully.",
        "payment_reference": pay_ref,
        "order_id": order.id,
        "order_status": order.status.value
    }

@router.post("/webhook", status_code=status.HTTP_200_OK)
async def payment_webhook_callback(
    payload: PaymentWebhookNotification,
    db: AsyncSession = Depends(get_db)
):
    """
    Asynchronous payment gateway callback webhook.
    Demonstrates webhook integration pattern for TCS/Enterprise interview requirements.
    """
    order = await OrderService.get_order_by_id(db, payload.order_id)
    
    if payload.status.upper() == "SUCCESS":
        order.status = OrderStatus.PAID
        order.payment_reference = payload.payment_reference
    else:
        order.status = OrderStatus.CANCELLED

    await db.commit()
    return {"status": "ACKNOWLEDGED", "order_id": order.id, "new_status": order.status.value}
