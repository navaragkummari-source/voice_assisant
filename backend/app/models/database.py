"""
MongoDB connection setup using Motor (async MongoDB driver)
for the AI-Powered Multilingual Voice Civic Assistant.
"""

import os
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional

# ---------------------------------------------------------------------------
# Connection singleton
# ---------------------------------------------------------------------------

_client: Optional[AsyncIOMotorClient] = None
_database: Optional[AsyncIOMotorDatabase] = None

from app.config import settings

MONGO_URI: str = os.getenv("MONGODB_URI", os.getenv("MONGO_URI", settings.MONGODB_URI if hasattr(settings, "MONGODB_URI") else "mongodb://localhost:27017"))
DATABASE_NAME: str = os.getenv("MONGO_DB_NAME", "civic_assistant")


async def connect_to_mongo() -> None:
    """Create the Motor client and cache the database reference."""
    global _client, _database
    _client = AsyncIOMotorClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    _database = _client[DATABASE_NAME]
    # Verify connectivity
    await _client.admin.command("ping")
    print(f"✅  Connected to MongoDB at {MONGO_URI}, database: {DATABASE_NAME}")


async def close_mongo_connection() -> None:
    """Gracefully close the Motor client."""
    global _client, _database
    if _client is not None:
        _client.close()
        _client = None
        _database = None
        print("🔌  MongoDB connection closed.")


def get_database() -> Optional[AsyncIOMotorDatabase]:
    """Return the cached database handle. May be None if running offline."""
    return _database


# ---------------------------------------------------------------------------
# Collection helpers
# ---------------------------------------------------------------------------

def get_users_collection():
    """Return the 'users' collection."""
    return get_database()["users"]


def get_complaints_collection():
    """Return the 'complaints' collection."""
    return get_database()["complaints"]


def get_tickets_collection():
    """Return the 'tickets' collection."""
    return get_database()["tickets"]


def get_departments_collection():
    """Return the 'departments' collection."""
    return get_database()["departments"]


def get_conversations_collection():
    """Return the 'conversations' collection."""
    return get_database()["conversations"]


def get_emergency_alerts_collection():
    """Return the 'emergency_alerts' collection."""
    return get_database()["emergency_alerts"]


def get_form_data_collection():
    """Return the 'form_data' collection."""
    return get_database()["form_data"]
