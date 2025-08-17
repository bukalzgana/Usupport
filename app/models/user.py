from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from app.models.common import Role

class UserModel(BaseModel):
    id: str | None = Field(default=None, alias="_id")
    full_name: str
    email: EmailStr
    hashed_password: str
    roles: list[Role] = [Role.ASSISTANCE_ENGINEER]
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        from_attributes = True