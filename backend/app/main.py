"""
FastAPI application entry point for the Voice Civic Assistant API.
"""

import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import settings

import os
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.models.database import connect_to_mongo, close_mongo_connection, get_database

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage startup and shutdown tasks."""
    print(f"🚀  Starting {settings.APP_NAME} v{settings.VERSION}")

    # Ensure upload directory exists
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    # Try connecting to MongoDB (graceful fallback if not running)
    try:
        await connect_to_mongo()
        db = get_database()
        from app.models.seed_data import seed_departments
        await seed_departments(db)
        print("✅  Connected to MongoDB & seeded departments")
    except Exception as e:
        print(f"⚠️   MongoDB connection skipped or failed: {e}")
        print("ℹ️   Continuing in Demo/In-Memory mode")

    if settings.DEMO_MODE:
        print("⚠️   Running in DEMO MODE — AI responses are mocked")

    yield

    # ── Shutdown ─────────────────────────────────────────────────
    try:
        await close_mongo_connection()
    except Exception:
        pass
    print("🔌  Application shutdown complete")


# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Voice Civic Assistant API",
    description=(
        "AI-powered multilingual voice assistant for civic services. "
        "Supports 8 Indian languages, voice-based complaint filing, "
        "emergency reporting, and department routing."
    ),
    version=settings.VERSION,
    lifespan=lifespan,
)

# ── CORS (configurable via CORS_ORIGINS env var; allows cross-device & deployed frontends) ──
cors_origins_env = os.getenv("CORS_ORIGINS", "*").strip()
if cors_origins_env == "*":
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    origins = [o.strip() for o in cors_origins_env.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# ── Routers (routes already declare their own /api/* prefixes) ────────────
from app.routes import voice, complaints, emergency, departments, users, civic  # noqa: E402

app.include_router(voice.router)
app.include_router(complaints.router)
app.include_router(emergency.router)
app.include_router(departments.router)
app.include_router(users.router)
app.include_router(civic.router)

# ── Static Uploads Mount ────────────────────────────────────────────────
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


# ── Root & Health ────────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
async def root():
    """API information and welcome message."""
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "description": "AI-Powered Multilingual Voice Civic Assistant",
        "docs": "/docs",
        "health": "/api/health",
        "supported_languages": settings.SUPPORTED_LANGUAGES,
        "demo_mode": settings.DEMO_MODE,
    }


@app.get("/api/health", tags=["Health"])
async def health_check():
    """Health-check endpoint used by load balancers and monitoring."""
    db_status = "connected"
    try:
        if db_client:
            await db_client.admin.command("ping")
        else:
            db_status = "disconnected"
    except Exception:
        db_status = "error"

    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.VERSION,
        "database": db_status,
        "demo_mode": settings.DEMO_MODE,
    }
