from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings

client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None

async def connect_to_mongo():
    global client, _db
    client = AsyncIOMotorClient(settings.MONGO_URI)
    _db = client[settings.MONGO_DB]

    # Create indexes
    await _db.users.create_index("email", unique=True)
    await _db.tickets.create_index([("created_at", 1)])
    await _db.tickets.create_index([("status", 1)])
    await _db.tickets.create_index([("creator_id", 1)])
    await _db.tickets.create_index([("assigned_to", 1)])

async def close_mongo_connection():
    global client
    if client:
        client.close()


def db() -> AsyncIOMotorDatabase:
    assert _db is not None, "Database not initialized"
    return _db
