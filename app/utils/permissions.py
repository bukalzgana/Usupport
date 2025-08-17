from fastapi import HTTPException, status
from app.models.common import Role


def require_role(user: dict, allowed: list[Role]):
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    user_roles = set(user.get("roles", []))
    if not user_roles.intersection(set(allowed)):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")