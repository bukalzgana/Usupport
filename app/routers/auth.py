from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from app.core.security import verify_password, create_access_token
from app.schemas.auth import Token, LoginRequest
from app.db.mongo import db
from pydantic import EmailStr

router = APIRouter(prefix="/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

async def get_user_by_email(email: EmailStr):
    return await db().users.find_one({"email": email})

async def get_current_user(token: str = Depends(oauth2_scheme)):
    from app.core.security import decode_token
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user_id = payload.get("sub")
    user = await db().users.find_one({"_id": user_id})
    if not user or not user.get("is_active", True):
        raise HTTPException(status_code=401, detail="Inactive or not found")
    return user

@router.post("/login", response_model=Token)
async def login(data: LoginRequest):
    user = await get_user_by_email(data.email)
    if not user or not verify_password(data.password, user.get("hashed_password", "")):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    token = create_access_token({"sub": str(user["_id"]), "email": user["email"], "roles": user.get("roles", [])})
    return Token(access_token=token)

@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    user = current_user.copy()
    user["id"] = user.pop("_id")
    user.pop("hashed_password", None)
    return user