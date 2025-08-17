from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from datetime import datetime
from app.routers.auth import get_current_user
from app.utils.permissions import require_role
from app.models.common import Role, TicketStatus
from app.schemas.ticket import TicketCreate, TicketOut, AssignBody, StatusBody, CommentBody
from app.db.mongo import db
from app.services.email import send_email_async

router = APIRouter(prefix="/tickets", tags=["tickets"])


# Helpers
async def _user_can_view_ticket(user: dict, ticket: dict) -> bool:
    if Role.ADMIN.value in user.get("roles", []) or Role.SOLUTION_ENGINEER.value in user.get("roles", []):
        return True
    return ticket.get("creator_id") == user.get("_id")


@router.post("/", response_model=TicketOut)
async def create_ticket(payload: TicketCreate, background: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    require_role(current_user, [Role.ASSISTANCE_ENGINEER, Role.ADMIN, Role.SOLUTION_ENGINEER])

    now = datetime.utcnow()
    doc = {
        "title": payload.title,
        "description": payload.description,
        "device_type": payload.device_type,
        "location": payload.location,
        "priority": payload.priority,
        "status": TicketStatus.OPEN.value,
        "creator_id": current_user["_id"],
        "creator_name": current_user["full_name"],
        "assigned_to": None,
        "assigned_to_name": None,
        "comments": [],
        "created_at": now,
        "updated_at": now,
    }
    res = await db().tickets.insert_one(doc)
    doc["_id"] = str(res.inserted_id)

    # Notify admins + solution engineers
    recipients = []
    async for u in db().users.find({"roles": {"$in": [Role.ADMIN.value, Role.SOLUTION_ENGINEER.value]}, "is_active": True}):
        recipients.append(u["email"])
    for to in set(recipients):
        background.add_task(send_email_async, to, f"New Ticket: {doc['title']}", f"<p>New ticket created by {doc['creator_name']}</p>")

    out = doc.copy()
    out["id"] = out.pop("_id")
    out["created_at"] = out["created_at"].isoformat()
    out["updated_at"] = out["updated_at"].isoformat()
    return out


@router.get("/")
async def list_tickets(status: TicketStatus | None = None, assigned_to: str | None = None, current_user: dict = Depends(get_current_user)):
    query: dict = {}
    if status:
        query["status"] = status.value
    if assigned_to:
        query["assigned_to"] = assigned_to

    # Assistance engineer sees their own tickets only
    roles = set(current_user.get("roles", []))
    if Role.ASSISTANCE_ENGINEER.value in roles and not (Role.ADMIN.value in roles or Role.SOLUTION_ENGINEER.value in roles):
        query["creator_id"] = current_user["_id"]

    items = []
    async for t in db().tickets.find(query).sort("created_at", -1):
        t["id"] = str(t.pop("_id"))
        t["created_at"] = t["created_at"].isoformat()
        t["updated_at"] = t["updated_at"].isoformat()
        items.append(t)
    return items


@router.get("/{ticket_id}")
async def get_ticket(ticket_id: str, current_user: dict = Depends(get_current_user)):
    t = await db().tickets.find_one({"_id": {"$in": [ticket_id, getattr(ticket_id, 'oid', ticket_id)]}})
    if not t:
        t = await db().tickets.find_one({"_id": ticket_id})
    if not t:
        raise HTTPException(404, "Ticket not found")
    if not await _user_can_view_ticket(current_user, t):
        raise HTTPException(403, "Forbidden")
    t["id"] = str(t.pop("_id"))
    t["created_at"] = t["created_at"].isoformat()
    t["updated_at"] = t["updated_at"].isoformat()
    return t


@router.patch("/{ticket_id}/assign")
async def assign_ticket(ticket_id: str, payload: AssignBody, background: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    require_role(current_user, [Role.SOLUTION_ENGINEER, Role.ADMIN])

    assignee = await db().users.find_one({"_id": payload.assignee_user_id})
    if not assignee or Role.SOLUTION_ENGINEER.value not in assignee.get("roles", []):
        raise HTTPException(400, "Assignee must be a Solution Engineer")

    res = await db().tickets.update_one({"_id": ticket_id}, {"$set": {"assigned_to": assignee["_id"], "assigned_to_name": assignee["full_name"], "updated_at": datetime.utcnow()}})
    if res.matched_count == 0:
        raise HTTPException(404, "Ticket not found")

    t = await db().tickets.find_one({"_id": ticket_id})

    # Notify assignee
    background.add_task(send_email_async, assignee["email"], f"Assigned Ticket: {t['title']}", f"<p>You have been assigned ticket: {t['title']}</p>")

    t["id"] = str(t.pop("_id"))
    t["created_at"] = t["created_at"].isoformat()
    t["updated_at"] = t["updated_at"].isoformat()
    return t


@router.post("/{ticket_id}/comment")
async def add_comment(ticket_id: str, payload: CommentBody, background: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    # Only solution engineer or admin can comment for support
    require_role(current_user, [Role.SOLUTION_ENGINEER, Role.ADMIN])

    comment = {
        "author_id": current_user["_id"],
        "author_name": current_user["full_name"],
        "message": payload.message,
        "created_at": datetime.utcnow(),
    }
    res = await db().tickets.update_one({"_id": ticket_id}, {"$push": {"comments": comment}, "$set": {"updated_at": datetime.utcnow()}})
    if res.matched_count == 0:
        raise HTTPException(404, "Ticket not found")

    t = await db().tickets.find_one({"_id": ticket_id})

    # Notify creator
    creator = await db().users.find_one({"_id": t["creator_id"]})
    if creator:
        background.add_task(send_email_async, creator["email"], f"Ticket Update: {t['title']}", f"<p>New comment from {comment['author_name']}: {comment['message']}</p>")

    t["id"] = str(t.pop("_id"))
    t["created_at"] = t["created_at"].isoformat()
    t["updated_at"] = t["updated_at"].isoformat()
    return t


@router.patch("/{ticket_id}/status")
async def change_status(ticket_id: str, payload: StatusBody, background: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    # Only solution engineer or admin can move status; creator can close their own if resolved
    roles = set(current_user.get("roles", []))
    t = await db().tickets.find_one({"_id": ticket_id})
    if not t:
        raise HTTPException(404, "Ticket not found")

    allowed = False
    if Role.ADMIN.value in roles or Role.SOLUTION_ENGINEER.value in roles:
        allowed = True
    elif payload.status == TicketStatus.CLOSED and t.get("creator_id") == current_user.get("_id"):
        allowed = True

    if not allowed:
        raise HTTPException(403, "Forbidden")

    res = await db().tickets.update_one({"_id": ticket_id}, {"$set": {"status": payload.status.value, "updated_at": datetime.utcnow()}})
    if res.matched_count == 0:
        raise HTTPException(404, "Ticket not found")

    t = await db().tickets.find_one({"_id": ticket_id})

    # Notify creator & assignee
    recipients = []
    creator = await db().users.find_one({"_id": t["creator_id"]})
    if creator: recipients.append(creator["email"])
    if t.get("assigned_to"):
        assignee = await db().users.find_one({"_id": t["assigned_to"]})
        if assignee: recipients.append(assignee["email"])
    for to in set(recipients):
        background.add_task(send_email_async, to, f"Ticket Status: {t['title']} -> {t['status']}", f"<p>Status changed to <b>{t['status']}</b></p>")

    t["id"] = str(t.pop("_id"))
    t["created_at"] = t["created_at"].isoformat()
    t["updated_at"] = t["updated_at"].isoformat()
    return t


@router.get("/analytics/summary")
async def analytics_summary(current_user: dict = Depends(get_current_user)):
    # Admin-only analytics
    require_role(current_user, [Role.ADMIN])

    pipeline = [
        {"$group": {"_id": "$status", "count": {"$sum": 1}}}
    ]
    status_counts = {}
    async for row in db().tickets.aggregate(pipeline):
        status_counts[row["_id"]] = row["count"]

    total = sum(status_counts.values())
    return {"total": total, "by_status": status_counts}