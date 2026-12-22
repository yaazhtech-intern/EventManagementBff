import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any, Optional

from Executive.service.service import _enrich_event, list_events as _exec_list_events

from ..model.model import AdminCreate, AdminUpdate, EventUpdate
from ..repository.repository import (
    create_admin,
    delete_admin,
    delete_event_record,
    delete_student_record,
    get_admin_by_email,
    get_admin_by_id,
    get_all_admins,
    get_audit_logs,
    get_event_record,
    get_student_record,
    list_event_records,
    list_student_records,
    record_audit_log,
    update_admin,
    update_event_record,
)

PBKDF2_ITERATIONS = 200_000
TOKEN_TTL_SECONDS = int(os.getenv("AUTH_TOKEN_TTL_SECONDS", "3600"))
_SECRET_KEY = os.getenv("AUTH_SECRET_KEY", "change-me-in-production-event-portal")
ADMIN_ROLES = {"admin", "super_admin"}


# ---------------------------------------------------------------------------
# Security helpers (matches repo's PBKDF2 + HS256 JWT format; stdlib only)
# ---------------------------------------------------------------------------

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        algorithm, iterations_str, salt_hex, digest_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_str)
        salt = bytes.fromhex(salt_hex)
        expected_digest = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False

    candidate_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(candidate_digest, expected_digest)


def create_access_token(
    admin_id: int,
    email: str,
    role: str,
    expires_in: int = TOKEN_TTL_SECONDS,
) -> str:
    """Create an HS256 JWT access token for an authenticated admin."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(admin_id),
        "email": email,
        "role": role,
        "iat": now,
        "exp": now + expires_in,
    }
    encoded_header = _b64url_encode(
        json.dumps(header, separators=(",", ":")).encode("utf-8")
    )
    encoded_payload = _b64url_encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    )
    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = hmac.new(
        _SECRET_KEY.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    return f"{encoded_header}.{encoded_payload}.{_b64url_encode(signature)}"


def verify_access_token(token: str) -> dict[str, Any]:
    """Validate token header, signature, expiry, and role claims."""
    try:
        encoded_header, encoded_payload, encoded_sig = token.split(".", 2)
    except ValueError as exc:
        raise ValueError("Malformed access token") from exc

    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    expected_sig = hmac.new(
        _SECRET_KEY.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()

    try:
        header = json.loads(_b64url_decode(encoded_header).decode("utf-8"))
        provided_sig = _b64url_decode(encoded_sig)
        payload = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
    except (ValueError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid access token encoding") from exc

    if header.get("alg") != "HS256":
        raise ValueError("Unsupported token algorithm")

    if not hmac.compare_digest(provided_sig, expected_sig):
        raise ValueError("Invalid access token signature")

    if int(payload.get("exp", 0)) < int(time.time()):
        raise ValueError("Access token has expired")

    if payload.get("role") not in ADMIN_ROLES:
        raise ValueError("Insufficient role permissions")

    return payload


# ---------------------------------------------------------------------------
# Internal sanitizers & seeding
# ---------------------------------------------------------------------------

def _sanitize_admin(admin: dict) -> dict:
    return {
        "id": admin["id"],
        "name": admin["name"],
        "email": admin["email"],
        "role": admin["role"],
        "is_active": admin["is_active"],
        "created_at": admin["created_at"],
    }


def _sanitize_student(student: dict) -> dict:
    return {
        "id": student["id"],
        "name": student["name"],
        "email": student["email"],
    }


def _log_action(
    actor: dict,
    action: str,
    target_type: str,
    target_id: str | int,
    details: str,
) -> dict:
    return record_audit_log(
        {
            "admin_id": actor["id"],
            "admin_email": actor["email"],
            "action": action,
            "target_type": target_type,
            "target_id": str(target_id),
            "details": details,
        }
    )


def _count_active_super_admins() -> int:
    return sum(
        1
        for admin in get_all_admins()
        if admin["role"] == "super_admin" and admin["is_active"]
    )


def seed_default_admin() -> dict:
    """Seed the initial super_admin account if it does not already exist."""
    email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@tarang.local").strip().lower()
    existing = get_admin_by_email(email)
    if existing:
        return _sanitize_admin(existing)

    name = os.getenv("DEFAULT_ADMIN_NAME", "Super Admin").strip() or "Super Admin"
    password = os.getenv("DEFAULT_ADMIN_PASSWORD", "Admin@12345")

    created = create_admin(
        {
            "name": name,
            "email": email,
            "password": hash_password(password),
            "role": "super_admin",
            "is_active": True,
        }
    )
    return _sanitize_admin(created)


# ---------------------------------------------------------------------------
# Auth operations
# ---------------------------------------------------------------------------

def authenticate_admin(email: str, password: str) -> dict:
    """Verify admin credentials and issue an access token."""
    admin = get_admin_by_email(email)
    if not admin or not verify_password(password, admin["password"]):
        return {"error": "Invalid email or password", "status_code": 401}

    if not admin["is_active"]:
        return {"error": "Admin account is deactivated", "status_code": 403}

    token = create_access_token(
        admin_id=admin["id"],
        email=admin["email"],
        role=admin["role"],
        expires_in=TOKEN_TTL_SECONDS,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_TTL_SECONDS,
        "admin": _sanitize_admin(admin),
    }


def get_authenticated_admin(token: str) -> dict:
    """Resolve and validate the active admin associated with a bearer token."""
    payload = verify_access_token(token)
    try:
        admin_id = int(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise ValueError("Invalid token subject claim") from exc

    admin = get_admin_by_id(admin_id)
    if not admin:
        raise ValueError("Admin account no longer exists")
    if not admin["is_active"]:
        raise ValueError("Admin account is deactivated")
    return _sanitize_admin(admin)


# ---------------------------------------------------------------------------
# Admin account management (super_admin only at controller layer)
# ---------------------------------------------------------------------------

def list_admins() -> list[dict]:
    """Return all admin accounts without password hashes."""
    return [_sanitize_admin(admin) for admin in get_all_admins()]


def register_admin(actor: dict, admin_data: AdminCreate) -> dict:
    """Create a new admin or super_admin account."""
    if get_admin_by_email(admin_data.email):
        return {"error": "Admin email already registered", "status_code": 400}

    created = create_admin(
        {
            "name": admin_data.name,
            "email": admin_data.email,
            "password": hash_password(admin_data.password),
            "role": admin_data.role,
            "is_active": True,
        }
    )
    _log_action(
        actor=actor,
        action="CREATE_ADMIN",
        target_type="admin",
        target_id=created["id"],
        details=f"Created {created['role']} account for {created['email']}",
    )
    return _sanitize_admin(created)


def edit_admin(actor: dict, admin_id: int, admin_data: AdminUpdate) -> Optional[dict]:
    """Update an admin account while preserving at least one active super_admin."""
    existing = get_admin_by_id(admin_id)
    if not existing:
        return None

    updated_fields = admin_data.model_dump(exclude_unset=True)

    if "email" in updated_fields and updated_fields["email"] is not None:
        conflict = get_admin_by_email(updated_fields["email"])
        if conflict and conflict["id"] != admin_id:
            return {"error": "Admin email already registered", "status_code": 400}

    if actor["id"] == admin_id and updated_fields.get("is_active") is False:
        return {"error": "Cannot deactivate your own account", "status_code": 400}

    demoting_super = (
        existing["role"] == "super_admin"
        and existing["is_active"]
        and (
            updated_fields.get("role") == "admin"
            or updated_fields.get("is_active") is False
        )
    )
    if demoting_super and _count_active_super_admins() <= 1:
        return {
            "error": "Cannot demote or deactivate the last active super_admin",
            "status_code": 400,
        }

    if "password" in updated_fields and updated_fields["password"] is not None:
        updated_fields["password"] = hash_password(updated_fields["password"])

    updated = update_admin(admin_id, updated_fields)
    if not updated:
        return None

    changed_keys = ", ".join(sorted(updated_fields.keys())) or "no fields"
    _log_action(
        actor=actor,
        action="UPDATE_ADMIN",
        target_type="admin",
        target_id=admin_id,
        details=f"Updated admin {updated['email']} ({changed_keys})",
    )
    return _sanitize_admin(updated)


def remove_admin(actor: dict, admin_id: int) -> Optional[dict]:
    """Delete an admin account while preventing self-delete or removing last super_admin."""
    existing = get_admin_by_id(admin_id)
    if not existing:
        return None

    if actor["id"] == admin_id:
        return {"error": "Cannot delete your own account", "status_code": 400}

    if (
        existing["role"] == "super_admin"
        and existing["is_active"]
        and _count_active_super_admins() <= 1
    ):
        return {
            "error": "Cannot delete the last active super_admin",
            "status_code": 400,
        }

    removed = delete_admin(admin_id)
    if not removed:
        return None

    _log_action(
        actor=actor,
        action="DELETE_ADMIN",
        target_type="admin",
        target_id=admin_id,
        details=f"Deleted {removed['role']} account {removed['email']}",
    )
    return _sanitize_admin(removed)


# ---------------------------------------------------------------------------
# Student management
# ---------------------------------------------------------------------------

def list_students(search: Optional[str] = None) -> dict:
    """List students with optional name/email search."""
    students = [_sanitize_student(user) for user in list_student_records()]
    if search and search.strip():
        query = search.strip().lower()
        students = [
            student
            for student in students
            if query in student["name"].lower() or query in student["email"].lower()
        ]
    return {
        "total": len(students),
        "students": students,
    }


def find_student(student_id: int) -> Optional[dict]:
    """Fetch a single student without exposing their password hash."""
    student = get_student_record(student_id)
    return _sanitize_student(student) if student else None


def remove_student(actor: dict, student_id: int) -> Optional[dict]:
    """Delete a student account and write an audit log entry."""
    removed = delete_student_record(student_id)
    if not removed:
        return None

    sanitized = _sanitize_student(removed)
    _log_action(
        actor=actor,
        action="DELETE_STUDENT",
        target_type="student",
        target_id=student_id,
        details=f"Deleted student {sanitized['name']} ({sanitized['email']})",
    )
    return sanitized


# ---------------------------------------------------------------------------
# Event management
# ---------------------------------------------------------------------------

def list_admin_events(
    category: Optional[str] = None,
    day: Optional[int] = None,
    event_date: Optional[str] = None,
    search: Optional[str] = None,
    sort: str = "time",
) -> dict:
    """List events using the shared Executive event enrichment & filtering logic."""
    return _exec_list_events(
        category=category,
        day=day,
        event_date=event_date,
        search=search,
        sort=sort,
    )


def find_admin_event(event_id: str) -> Optional[dict]:
    """Fetch full enriched details for a single event."""
    raw = get_event_record(event_id)
    return _enrich_event(raw) if raw else None


def edit_admin_event(
    actor: dict,
    event_id: str,
    event_data: EventUpdate,
) -> Optional[dict]:
    """Update an existing event as an admin and record an audit log."""
    existing = get_event_record(event_id)
    if not existing:
        return None

    updated_fields = event_data.model_dump(exclude_unset=True)
    if "date" in updated_fields and updated_fields["date"] is not None:
        updated_fields["date"] = updated_fields["date"].isoformat()

    new_capacity = updated_fields.get("capacity", existing["capacity"])
    new_sold = updated_fields.get("sold", existing["sold"])
    if new_sold > new_capacity:
        return {
            "error": "Sold tickets cannot exceed total capacity",
            "status_code": 400,
        }

    updated = update_event_record(event_id, updated_fields)
    if not updated:
        return None

    changed_keys = ", ".join(sorted(updated_fields.keys())) or "no fields"
    _log_action(
        actor=actor,
        action="UPDATE_EVENT",
        target_type="event",
        target_id=event_id,
        details=f"Updated event '{updated['name']}' ({changed_keys})",
    )
    return _enrich_event(updated)


def remove_admin_event(actor: dict, event_id: str) -> Optional[dict]:
    """Delete an event as an admin and record an audit log."""
    deleted = delete_event_record(event_id)
    if not deleted:
        return None

    enriched = _enrich_event(deleted)
    _log_action(
        actor=actor,
        action="DELETE_EVENT",
        target_type="event",
        target_id=event_id,
        details=f"Deleted event '{enriched['name']}' ({enriched['category']})",
    )
    return enriched


# ---------------------------------------------------------------------------
# Dashboard & audit logs
# ---------------------------------------------------------------------------

def list_audit_logs(
    target_type: Optional[str] = None,
    limit: int = 100,
) -> dict:
    """Return audit logs newest-first."""
    logs = get_audit_logs(target_type=target_type, limit=limit)
    return {
        "total": len(logs),
        "logs": logs,
    }


def get_admin_dashboard() -> dict:
    """Aggregate platform summary metrics for the admin dashboard."""
    admins = get_all_admins()
    students = list_student_records()
    events = list_event_records()
    total_seats = sum(ev["capacity"] for ev in events)
    total_booked = sum(ev["sold"] for ev in events)

    return {
        "total_admins": len(admins),
        "active_admins": sum(1 for admin in admins if admin["is_active"]),
        "total_students": len(students),
        "total_events": len(events),
        "total_seats": total_seats,
        "total_booked": total_booked,
        "recent_actions": get_audit_logs(limit=10),
    }
