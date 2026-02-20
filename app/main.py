"""FastAPI application entry point"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.cache import close_redis, get_redis
from app.config import get_settings
from app.database import async_engine
from app.message_queue import close_rabbitmq, get_rabbitmq_exchange
from app.models import *  # noqa: F401, F403
from sqlmodel import SQLModel

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    await get_redis()
    if settings.MESSAGE_QUEUE_TYPE == "rabbitmq":
        await get_rabbitmq_exchange()
    
    # Create database tables (in production, use Alembic migrations)
    async with async_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    yield
    
    # Shutdown
    await close_redis()
    if settings.MESSAGE_QUEUE_TYPE == "rabbitmq":
        await close_rabbitmq()


app = FastAPI(
    title="TempleSeva API",
    description="Temple Donation & Accounting Platform",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "TempleSeva API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


# Import and include routers
from app.api import (
    auth,
    receipts,
    donations,
    reports,
    tasks,
    dashboard,
    donors,
    categories,
    bank_import,
    reconciliation,
    volunteer,
    websocket_fsm,
)

app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(receipts.router, prefix=settings.API_PREFIX)
app.include_router(donations.router, prefix=settings.API_PREFIX)
app.include_router(reports.router, prefix=settings.API_PREFIX)
app.include_router(tasks.router, prefix=settings.API_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_PREFIX)
app.include_router(donors.router, prefix=settings.API_PREFIX)
app.include_router(categories.router, prefix=settings.API_PREFIX)
app.include_router(bank_import.router, prefix=settings.API_PREFIX)
app.include_router(reconciliation.router, prefix=settings.API_PREFIX)
app.include_router(volunteer.router, prefix=settings.API_PREFIX)
app.include_router(websocket_fsm.router, prefix=settings.API_PREFIX)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development",
    )
