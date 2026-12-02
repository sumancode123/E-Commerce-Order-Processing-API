from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from fastapi import HTTPException, status
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate
from app.core.redis import redis_client

CACHE_KEY_PRODUCTS_LIST = "products:list:all"
CACHE_TTL_SECONDS = 300  # 5 minutes

class ProductService:
    @staticmethod
    async def get_all_products(
        db: AsyncSession,
        category: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Product]:
        """Fetches product list with Redis caching for high throughput."""
        cache_key = f"products:cat_{category}_s{skip}_l{limit}"
        cached_data = await redis_client.get_json(cache_key)

        if cached_data:
            # Reconstruct models or dicts from cache
            return [Product(**item) for item in cached_data]

        query = select(Product).where(Product.is_active == True)
        if category:
            query = query.where(Product.category.ilike(f"%{category}%"))
        
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        products = result.scalars().all()

        # Cache product data
        serializable_products = [
            {
                "id": p.id,
                "title": p.title,
                "description": p.description,
                "price": p.price,
                "stock_quantity": p.stock_quantity,
                "category": p.category,
                "is_active": p.is_active,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "updated_at": p.updated_at.isoformat() if p.updated_at else None,
            }
            for p in products
        ]
        await redis_client.set_json(cache_key, serializable_products, expire_seconds=CACHE_TTL_SECONDS)
        return list(products)

    @staticmethod
    async def get_product_by_id(db: AsyncSession, product_id: int) -> Product:
        """Fetches single product detail by ID with single-item caching."""
        cache_key = f"product:{product_id}"
        cached_data = await redis_client.get_json(cache_key)

        if cached_data:
            return Product(**cached_data)

        query = select(Product).where(Product.id == product_id)
        result = await db.execute(query)
        product = result.scalar_one_or_none()

        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with ID {product_id} not found."
            )

        serializable = {
            "id": product.id,
            "title": product.title,
            "description": product.description,
            "price": product.price,
            "stock_quantity": product.stock_quantity,
            "category": product.category,
            "is_active": product.is_active,
            "created_at": product.created_at.isoformat() if product.created_at else None,
            "updated_at": product.updated_at.isoformat() if product.updated_at else None,
        }
        await redis_client.set_json(cache_key, serializable, expire_seconds=CACHE_TTL_SECONDS)
        return product

    @staticmethod
    async def create_product(db: AsyncSession, product_in: ProductCreate) -> Product:
        """Creates product and invalidates cache."""
        product = Product(
            title=product_in.title,
            description=product_in.description,
            price=product_in.price,
            stock_quantity=product_in.stock_quantity,
            category=product_in.category,
            is_active=True
        )
        db.add(product)
        await db.commit()
        await db.refresh(product)

        # Invalidate related list cache
        await redis_client.delete(CACHE_KEY_PRODUCTS_LIST)
        return product

    @staticmethod
    async def update_product(db: AsyncSession, product_id: int, product_in: ProductUpdate) -> Product:
        """Updates product and flushes obsolete cache entries."""
        product = await ProductService.get_product_by_id(db, product_id)
        
        update_data = product_in.model_dump(exclude_unset=True)
        for field, val in update_data.items():
            setattr(product, field, val)

        await db.commit()
        await db.refresh(product)

        # Cache Invalidation
        await redis_client.delete(f"product:{product_id}")
        await redis_client.delete(CACHE_KEY_PRODUCTS_LIST)
        return product

    @staticmethod
    async def delete_product(db: AsyncSession, product_id: int) -> bool:
        """Soft-deletes or deactivates product."""
        product = await ProductService.get_product_by_id(db, product_id)
        product.is_active = False
        await db.commit()

        # Cache Invalidation
        await redis_client.delete(f"product:{product_id}")
        await redis_client.delete(CACHE_KEY_PRODUCTS_LIST)
        return True
