from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

from Executive.model.model import EventListResponse, EventResponse, EventUpdate

AdminRole = Literal["admin", "super_admin"]


def _normalize_email(value: str) -> str:
    cleaned = value.strip().lower()
    if "@" not in cleaned or "." not in cleaned.split("@", 1)[-1]:
        raise ValueError("Must be a valid email address")
    return cleaned


class AdminLogin(BaseModel):
    """Credentials payload for admin login."""

    email: str = Field(..., min_length=3, max_length=150)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)


class AdminCreate(BaseModel):
    """Payload used by a super_admin to create a new admin account."""

    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=3, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    role: AdminRole = "admin"

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)


class AdminUpdate(BaseModel):
    """Payload for updating an existing admin account."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[str] = Field(default=None, min_length=3, max_length=150)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    role: Optional[AdminRole] = None
    is_active: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def strip_optional_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_optional_email(cls, value: Optional[str]) -> Optional[str]:
        return _normalize_email(value) if value is not None else None


class AdminResponse(BaseModel):
    """Public admin account representation (password omitted)."""

    id: int
    name: str
    email: str
    role: AdminRole
    is_active: bool
    created_at: str


class AdminLoginResponse(BaseModel):
    """Response returned upon successful admin authentication."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    admin: AdminResponse


class StudentResponse(BaseModel):
    """Student summary returned to the admin console (password omitted)."""

    id: int
    name: str
    email: str


class StudentListResponse(BaseModel):
    """List wrapper for students."""

    total: int
    students: list[StudentResponse]


class AdminDeleteStudentResponse(BaseModel):
    """Confirmation payload after deleting a student."""

    message: str
    student: StudentResponse


class AdminDeleteEventResponse(BaseModel):
    """Confirmation payload after deleting an event."""

    message: str
    event: EventResponse


class AuditLogEntry(BaseModel):
    """Immutable audit record for administrative actions."""

    id: int
    admin_id: int
    admin_email: str
    action: str
    target_type: str
    target_id: str
    details: str
    timestamp: str


class AuditLogListResponse(BaseModel):
    """List wrapper for audit log records."""

    total: int
    logs: list[AuditLogEntry]


class AdminDashboardResponse(BaseModel):
    """High-level platform counts for the admin dashboard."""

    total_admins: int
    active_admins: int
    total_students: int
    total_events: int
    total_seats: int
    total_booked: int
    recent_actions: list[AuditLogEntry]


__all__ = [
    "AdminCreate",
    "AdminDashboardResponse",
    "AdminDeleteEventResponse",
    "AdminDeleteStudentResponse",
    "AdminLogin",
    "AdminLoginResponse",
    "AdminResponse",
    "AdminRole",
    "AdminUpdate",
    "AuditLogEntry",
    "AuditLogListResponse",
    "EventListResponse",
    "EventResponse",
    "EventUpdate",
    "StudentListResponse",
    "StudentResponse",
]
