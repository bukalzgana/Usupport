from pydantic import BaseModel
from app.models.common import TicketStatus

class TicketCreate(BaseModel):
    title: str
    description: str
    device_type: str
    location: str | None = None
    priority: int = 3

class TicketOut(BaseModel):
    id: str
    title: str
    description: str
    device_type: str
    location: str | None
    priority: int
    status: TicketStatus
    creator_id: str
    creator_name: str
    assigned_to: str | None
    assigned_to_name: str | None
    comments: list[dict]
    created_at: str
    updated_at: str

class AssignBody(BaseModel):
    assignee_user_id: str

class StatusBody(BaseModel):
    status: TicketStatus

class CommentBody(BaseModel):
    message: str