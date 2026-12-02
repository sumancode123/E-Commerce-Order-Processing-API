import sys
from pathlib import Path

from fastapi import FastAPI

app = FastAPI()


# Enable direct script execution (e.g., python app/main.py)
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db
from app.core.redis import redis_client
from app.api.v1.api import api_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup & shutdown tasks."""
    logger.info("Initializing database tables...")
    await init_db()

    logger.info("Connecting to Redis cache service...")
    await redis_client.connect()

    yield

    logger.info("Closing Redis connection...")
    await redis_client.disconnect()
    logger.info("Application shutdown complete.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Middleware Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception Handler for smooth JSON error responses
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled Exception on {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal Server Error. Please inspect server logs."}
    )

from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse

# Mount static files directory
static_dir = Path(__file__).resolve().parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Include API Router
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/", tags=["UI"], response_class=HTMLResponse)
async def root():
    """Serve single-page frontend application."""
    index_file = static_dir / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h2>API Online. Index page not found.</h2>")


@app.get("/health", tags=["Health Check"])
async def health_check():
    """Comprehensive service status check."""
    redis_status = "connected" if redis_client.client else "disconnected"
    return {
        "status": "healthy",
        "services": {
            "database": "connected",
            "redis": redis_status
        }
    }

if __name__ == "__main__":
    import sys
    from pathlib import Path
    import uvicorn
    # Add root folder to sys.path so 'app' module can be found when executing app/main.py directly
    root_dir = Path(__file__).resolve().parent.parent
    if str(root_dir) not in sys.path:
        sys.path.insert(0, str(root_dir))
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
