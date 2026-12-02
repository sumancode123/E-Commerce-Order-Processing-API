import asyncio
import logging
from sqlalchemy.future import select
from app.core.database import AsyncSessionLocal, init_db
from app.models.user import User, UserRole
from app.models.product import Product
from app.core.security import get_password_hash

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed_data")

async def seed():
    logger.info("Initializing database metadata...")
    await init_db()

    async with AsyncSessionLocal() as session:
        # Seed Admin User
        admin_email = "admin@tcs-ecommerce.com"
        res = await session.execute(select(User).where(User.email == admin_email))
        admin_user = res.scalar_one_or_none()

        if not admin_user:
            admin_user = User(
                email=admin_email,
                full_name="Enterprise Admin",
                hashed_password=get_password_hash("Admin123!"),
                role=UserRole.ADMIN,
                is_active=True
            )
            session.add(admin_user)
            logger.info("Seeded Admin User: admin@tcs-ecommerce.com / Admin123!")
        else:
            logger.info("Admin user already exists.")

        # Seed Customer User
        customer_email = "customer@tcs-ecommerce.com"
        res = await session.execute(select(User).where(User.email == customer_email))
        customer_user = res.scalar_one_or_none()

        if not customer_user:
            customer_user = User(
                email=customer_email,
                full_name="John Customer",
                hashed_password=get_password_hash("Customer123!"),
                role=UserRole.CUSTOMER,
                is_active=True
            )
            session.add(customer_user)
            logger.info("Seeded Customer User: customer@tcs-ecommerce.com / Customer123!")
        else:
            logger.info("Customer user already exists.")

        # Seed Products
        products_to_seed = [
            {
                "title": "MacBook Pro 16-inch M3 Max",
                "description": "High-performance laptop with 36GB Unified Memory & 1TB SSD storage.",
                "price": 2499.99,
                "stock_quantity": 50,
                "category": "Electronics"
            },
            {
                "title": "Wireless Noise-Canceling Headphones",
                "description": "Premium over-ear headphones with 30-hour battery life and spatial audio.",
                "price": 299.50,
                "stock_quantity": 150,
                "category": "Electronics"
            },
            {
                "title": "Ergonomic Mechanical Keyboard",
                "description": "RGB backlight mechanical keyboard with hot-swappable tactile switches.",
                "price": 129.99,
                "stock_quantity": 200,
                "category": "Electronics"
            },
            {
                "title": "Ultra-Wide 34\" Curved Gaming Monitor",
                "description": "144Hz WQHD curved monitor with HDR400 and ultra-fast 1ms response time.",
                "price": 549.00,
                "stock_quantity": 30,
                "category": "Electronics"
            },
            {
                "title": "Cotton Graphic Hoodie",
                "description": "100% premium heavy fleece hoodie designed for everyday comfort.",
                "price": 49.99,
                "stock_quantity": 300,
                "category": "Apparel"
            },
            {
                "title": "Smart Fitness Watch",
                "description": "Waterproof smart watch with heart rate tracking, GPS, and sleep analysis.",
                "price": 199.99,
                "stock_quantity": 80,
                "category": "Accessories"
            }
        ]

        for p_data in products_to_seed:
            prod_res = await session.execute(select(Product).where(Product.title == p_data["title"]))
            existing_p = prod_res.scalar_one_or_none()
            if not existing_p:
                prod = Product(**p_data, is_active=True)
                session.add(prod)
                logger.info(f"Seeded Product: {p_data['title']} - ${p_data['price']}")

        await session.commit()
        logger.info("Database seeding completed successfully!")

if __name__ == "__main__":
    asyncio.run(seed())
