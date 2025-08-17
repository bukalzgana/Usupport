from fastapi import APIRouter, Depends, HTTPException, status
from app.routers.auth import get_current_user
from app.utils.permissions import require_role
from app.models.common import Role
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.core.security import hash_password
from app.db.mongo import db
from bson import ObjectId

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", response_model=UserOut)
async def create_user(payload: UserCreate, current_user: dict = Depends(get_current_user)):
    require_role(current_user, [Role.ADMIN])

    existing = await db().users.find_one({"email": payload.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    doc = {
        "_id": str(ObjectId()),
        "full_name": payload.full_name,
        "email": payload.email,
        "hashed_password": hash_password(payload.password),
        "roles": [r.value for r in payload.roles],
        "is_active": payload.is_active,
    }
    await db().users.insert_one(doc)
    return {"id": doc["_id"], "full_name": doc["full_name"], "email": doc["email"], "roles": doc["roles"], "is_active": doc["is_active"]}

@router.get("/", response_model=list[UserOut])
async def list_users(current_user: dict = Depends(get_current_user)):
    require_role(current_user, [Role.ADMIN])
    items = []
    async for u in db().users.find({}, {"hashed_password": 0}).sort("full_name", 1):
        u["id"] = u.pop("_id")
        items.append(u)
    return items

@router.patch("/{user_id}")
async def update_user(user_id: str, payload: UserUpdate, current_user: dict = Depends(get_current_user)):
    require_role(current_user, [Role.ADMIN])
    update = {k: v for k, v in payload.dict(exclude_unset=True).items()}
    if "roles" in update:
        update["roles"] = [r.value for r in update["roles"]]
    res = await db().users.update_one({"_id": user_id}, {"$set": update})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    u = await db().users.find_one({"_id": user_id}, {"hashed_password": 0})
    u["id"] = u.pop("_id")
    return u

@router.delete("/{user_id}")
async def delete_user(user_id: str, current_user: dict = Depends(get_current_user)):
    require_role(current_user, [Role.ADMIN])
    await db().users.delete_one({"_id": user_id})
    return {"ok": True}