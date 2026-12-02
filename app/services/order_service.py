import uuid
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload
from fastapi import HTTPException, status
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product
from app.schemas.order import OrderCreate, OrderStatusUpdate
from app.core.redis import redis_client

class OrderService:
    @staticmethod
    async def create_order(db: AsyncSession, user_id: int, order_in: OrderCreate) -> Order:
        """
        Creates an order with atomic stock verification and row locking (with_for_update)
        to prevent race conditions / double selling under high concurrent load.
        """
        async with db.begin_nested() if db.in_transaction() else db.begin():
            total_amount = 0.0
            order_items_to_create = []

            for item_in in order_in.items:
                # Pessimistic Row Lock on Product to handle concurrent checkouts safely
                query = select(Product).where(
                    Product.id == item_in.product_id,
                    Product.is_active == True
                ).with_for_update()
                
                result = await db.execute(query)
                product = result.scalar_one_or_none()

                if not product:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Product ID {item_in.product_id} is unavailable or does not exist."
                    )

                if product.stock_quantity < item_in.quantity:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Insufficient stock for '{product.title}'. Requested: {item_in.quantity}, Available: {product.stock_quantity}"
                    )

                # Deduct stock atomically
                product.stock_quantity -= item_in.quantity
                
                subtotal = product.price * item_in.quantity
                total_amount += subtotal

                order_item = OrderItem(
                    product_id=product.id,
                    unit_price=product.price,
                    quantity=item_in.quantity,
                    subtotal=subtotal
                )
                order_items_to_create.append(order_item)

            order_number = f"ORD-{uuid.uuid4().hex[:10].upper()}"

            order = Order(
                order_number=order_number,
                user_id=user_id,
                total_amount=round(total_amount, 2),
                status=OrderStatus.PENDING,
                shipping_address=order_in.shipping_address,
                items=order_items_to_create
            )

            db.add(order)
            await db.flush()

        await db.commit()

        # Invalidate product cache as inventory changed
        for item in order_in.items:
            await redis_client.delete(f"product:{item.product_id}")
        await redis_client.delete("products:list:all")

        # Fetch fully loaded order with items & products
        return await OrderService.get_order_by_id(db, order.id, user_id=user_id)

    @staticmethod
    async def get_order_by_id(db: AsyncSession, order_id: int, user_id: Optional[int] = None) -> Order:
        """Retrieves order detail with eagerly loaded order items and product info."""
        query = select(Order).options(
            joinedload(Order.items).joinedload(OrderItem.product)
        ).where(Order.id == order_id)

        if user_id:
            query = query.where(Order.user_id == user_id)

        result = await db.execute(query)
        result = result.unique()
        order = result.scalar_one_or_none()

        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order ID {order_id} not found."
            )
        return order

    @staticmethod
    async def get_user_orders(db: AsyncSession, user_id: int, skip: int = 0, limit: int = 50) -> List[Order]:
        """Retrieves list of orders placed by specific customer."""
        query = select(Order).options(
            joinedload(Order.items).joinedload(OrderItem.product)
        ).where(Order.user_id == user_id).order_by(Order.created_at.desc()).offset(skip).limit(limit)

        result = await db.execute(query)
        return list(result.scalars().unique().all())

    @staticmethod
    async def get_all_orders(db: AsyncSession, skip: int = 0, limit: int = 50) -> List[Order]:
        """Admin query to retrieve all system orders."""
        query = select(Order).options(
            joinedload(Order.items).joinedload(OrderItem.product)
        ).order_by(Order.created_at.desc()).offset(skip).limit(limit)

        result = await db.execute(query)
        return list(result.scalars().unique().all())

    @staticmethod
    async def update_order_status(db: AsyncSession, order_id: int, status_in: OrderStatusUpdate) -> Order:
        """Updates order status with stock replenishment if cancelled."""
        order = await OrderService.get_order_by_id(db, order_id)

        # Handle cancellation stock restore
        if status_in.status == OrderStatus.CANCELLED and order.status != OrderStatus.CANCELLED:
            for item in order.items:
                product_query = select(Product).where(Product.id == item.product_id).with_for_update()
                prod_res = await db.execute(product_query)
                prod = prod_res.scalar_one_or_none()
                if prod:
                    prod.stock_quantity += item.quantity
                    await redis_client.delete(f"product:{prod.id}")

        order.status = status_in.status
        await db.commit()
        await db.refresh(order)
        return order
