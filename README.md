# Enterprise High-Throughput E-Commerce & Order Processing API 🚀

An enterprise-ready, high-throughput backend API built with **Python FastAPI**, **PostgreSQL (Async SQLAlchemy 2.0)**, **Redis**, and **JWT Authentication**.

Designed specifically for **TCS Prime / Top Tier Tech Interviews and Placements**, this project demonstrates modern microservices-ready architecture, asynchronous database transactions, pessimistic row locking to prevent race conditions during high-volume flash sales, Redis caching, and automated testing.

---

## 🌟 Key Architectural Features

- **⚡ High-Throughput Asynchronous Engine**: Built with FastAPI and `asyncpg` for non-blocking I/O operations, capable of handling thousands of requests per second.
- **🔒 Concurrency & Stock Protection**: Implements `SELECT ... FOR UPDATE` pessimistic database row locking during order checkout to prevent race conditions and over-selling.
- **🚀 Redis Caching Layer**: Product catalog endpoints read directly from Redis cache with automatic cache invalidation on catalog updates.
- **🔑 Role-Based Security (RBAC)**: Dual JWT tokens (Access + Refresh) with Redis token blacklisting for instant logout revocation. Supports `CUSTOMER` and `ADMIN` role permissions.
- **💳 Payment Gateway Simulation**: Mock payment checkout flow & async callback webhook endpoints (`PENDING` ➔ `PAID` ➔ `PROCESSING` ➔ `SHIPPED` ➔ `DELIVERED`).
- **📊 Admin Dashboard Analytics**: Enterprise metrics endpoint calculating revenue, total customers, order volume, and catalog stock.
- **🐳 One-Command Containerization**: `docker-compose.yml` for launching PostgreSQL, Redis, and FastAPI app with a single command.

---

## 📁 Repository Architecture

```
E-Commerce,Order Processing API/
├── app/
│   ├── api/
│   │   ├── deps.py                  # JWT Auth & RBAC Dependency Injection
│   │   └── v1/
│   │       ├── api.py               # Router Aggregator
│   │       └── endpoints/
│   │           ├── auth.py          # Signup, Login, Logout, Profile
│   │           ├── products.py      # Product Catalog (Redis cached)
│   │           ├── orders.py        # High-Throughput Order Checkout
│   │           ├── payments.py      # Payment Processing & Webhooks
│   │           └── admin.py         # Analytics & Dashboard Metrics
│   ├── core/
│   │   ├── config.py                # Environment Configuration
│   │   ├── database.py              # Async SQLAlchemy Engine & Session provider
│   │   ├── redis.py                 # Redis Caching & In-Memory Fallback
│   │   └── security.py              # Bcrypt Hashing & JWT Token Generation
│   ├── models/                      # SQLAlchemy 2.0 ORM Models
│   │   ├── user.py                  # User & Role Schema
│   │   ├── product.py               # Product Catalog & Stock Schema
│   │   └── order.py                 # Order & OrderItem Schema
│   ├── schemas/                     # Pydantic v2 DTO Data Schemas
│   ├── services/                    # Business Logic Services
│   └── main.py                      # FastAPI Application Lifespan Entrypoint
├── tests/                           # Pytest Integration Suite
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_products.py
│   └── test_orders.py
├── seed_data.py                     # Initial Data Seeder (Admin, Customer, Products)
├── docker-compose.yml               # Postgres + Redis + API Orchestration
├── Dockerfile                       # Production Container Definition
├── requirements.txt                 # Project Dependencies
└── README.md                        # Master Setup & Interview Guide
```

---

## ⚡ Quickstart Guide

### Option 1: Run with Docker Compose (Recommended)

Run the full enterprise stack (FastAPI + PostgreSQL + Redis) in one command:

```bash
docker-compose up --build
```
The API will be live at `http://localhost:8000/docs`.

---

### Option 2: Run Locally (Python Virtual Environment)

#### 1. Clone & Setup Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows Powershell:
.\venv\Scripts\Activate.ps1

# Activate on Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### 2. Seed Initial Database & Pre-filled Accounts

```bash
python seed_data.py
```

This will automatically set up SQLite/Postgres DB tables and pre-fill credentials:
- **Admin Account**: `admin@tcs-ecommerce.com` / `Admin123!`
- **Customer Account**: `customer@tcs-ecommerce.com` / `Customer123!`
- **Catalog Products**: Laptops, Headphones, Keyboards, Monitors, Hoodies, Smart Watches.

#### 3. Launch FastAPI Development Server

```bash
uvicorn app.main:app --reload
```

Open your browser and navigate to:
- **Swagger Interactive API Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc Documentation**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 🧪 Running Automated Tests

Run the full integration test suite using `pytest`:

```bash
pytest -v
```

Tests include:
- `test_auth.py`: User registration, JWT login token issuance, invalid password rejection.
- `test_products.py`: Product creation, retrieval, and cache operations.
- `test_orders.py`: High-concurrency checkout flow, total price calculation, and automatic stock deduction.

---

## 🎯 TCS & Tech Interview Q&A Cheatsheet

Use these points to explain the project in interviews:

### Q1: How does your system handle high concurrency during flash sales when thousands of users order simultaneously?
> **Answer**: We use pessimistic database row locking (`with_for_update()`) inside an async SQL transaction. When an order request arrives, the system locks the target product row, verifies that `stock_quantity >= requested_quantity`, deducts the stock, and commits the transaction. If stock is insufficient, it rolls back gracefully. This completely prevents race conditions and over-selling.

### Q2: Why did you choose Redis alongside PostgreSQL?
> **Answer**: Product catalog listing pages receive heavy read traffic. Reading directly from PostgreSQL for every page load creates DB bottlenecks. We cache popular product lists in Redis with a 5-minute TTL. On product updates or new purchases, our service invalidates the corresponding Redis cache keys. Additionally, Redis stores revoked JWT tokens for instant logout security.

### Q3: How is Authentication and Authorization managed?
> **Answer**: We use OAuth2 with JWT (JSON Web Tokens) signed via HS256. Passwords are stored securely as bcrypt hashes. We use FastAPI's dependency injection (`Depends(get_current_user)` and `Depends(get_current_admin_user)`) to enforce Role-Based Access Control (RBAC).

### Q4: How is this application designed for horizontal scalability?
> **Answer**: The FastAPI app is completely stateless. Authentication relies on self-contained JWT tokens and centralized Redis token revoking. Database sessions and Redis connections are pooled asynchronously. Multiple instances of the FastAPI Docker container can run behind a NGINX load balancer without session stickiness issues.

---

## 📝 License

This project is open-source and free to use for interview preparation, TCS placement demonstrations, and educational purposes.
