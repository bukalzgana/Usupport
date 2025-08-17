import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.db.mongo import db, connect_to_mongo, close_mongo_connection
from app.models.user import UserModel as User
from app.core.security import hash_password as get_password_hash
from app.core.config import settings
import asyncio

async def create_admin():
    await connect_to_mongo()
    
    existing_admin = await db().users.find_one({"email": settings.ADMIN_EMAIL})
    if existing_admin:
        print("Admin already exists.")
    else:
        admin_doc = {
            "email": settings.ADMIN_EMAIL,
            "hashed_password": get_password_hash(settings.ADMIN_PASSWORD),
            "full_name": "Administrator",
            "is_active": True,
            "roles": ["admin"]
        }
        result = await db().users.insert_one(admin_doc)
        print(f"Admin created with id: {result.inserted_id}")
    
    await close_mongo_connection()

if __name__ == "__main__":
    asyncio.run(create_admin())
