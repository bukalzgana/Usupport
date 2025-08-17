from pydantic import BaseModel, EmailStr
from app.models.common import Role

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    roles: list[Role]
    is_active: bool = True

class UserOut(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    roles: list[Role]
    is_active: bool

class UserUpdate(BaseModel):
    full_name: str | None = None
    roles: list[Role] | None = None
    is_active: bool | None = None