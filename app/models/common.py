from enum import StrEnum

class Role(StrEnum):
    ADMIN = "admin"
    SOLUTION_ENGINEER = "solution_engineer"
    ASSISTANCE_ENGINEER = "assistance_engineer"

class TicketStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"