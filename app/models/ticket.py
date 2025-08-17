from pydantic import BaseModel, Field
from datetime import datetime
from app.models.common import TicketStatus

class Comment(BaseModel):
    author_id: str
    author_name: str
    message: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class TicketModel(BaseModel):
    id: str | None = Field(default=None, alias="_id")
    title: str
    description: str
    device_type: str  # e.g., MDU/ONT/OLT/etc.
    location: str | None = None
    priority: int = 3  # 1=High,2=Med,3=Low

    status: TicketStatus = TicketStatus.OPEN
    creator_id: str
    creator_name: str

    assigned_to: str | None = None  # user id (solution engineer)
    assigned_to_name: str | None = None

    comments: list[Comment] = []

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        from_attributes = True