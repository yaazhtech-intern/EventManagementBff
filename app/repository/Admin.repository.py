from copy import deepcopy
from datetime import datetime, timezone
from typing import Optional

from app.repository.repository import (
    delete_user as _delete_student_user,
    get_all_users as _get_all_student_users,
    get_user_by_id as _get_student_user_by_id,
    update_user as _update_student_user,
)
from Executive.repository.repository import (
    delete_event as _delete_exec_event,
    get_all_events as _get_all_exec_events,
    get_event_by_id as _get_exec_event_by_id,
    update_event as _update_exec_event,
)

# In-memory storage for admins and audit logs (matches app/ and Executive/ repositories).
admins_store: dict[int, dict] = {}
_admin_id_counter = 1

audit_logs_store: list[dict] = []
_audit_log_id_counter = 1


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Admin account repository operations
# ---------------------------------------------------------------------------

def create_admin(admin_data: dict) -> dict:
    """Persist a new admin record and return a copy."""
    global _admin_id_counter

    admin_id = _admin_id_counter
    _admin_id_counter += 1

    record = {
        "id": admin_id,
        "name": admin_data["name"],
        "email": admin_data["email"].lower(),
        "password": admin_data["password"],
        "role": admin_data["role"],
        "is_active": admin_data.get("is_active", True),
        "created_at": admin_data.get("created_at", _utc_now_iso()),
    }
    admins_store[admin_id] = record
    return deepcopy(record)


def get_all_admins() -> list[dict]:
    """Return copies of all stored admin accounts."""
    return [deepcopy(admin) for admin in admins_store.values()]


def get_admin_by_id(admin_id: int) -> Optional[dict]:
    """Fetch a single admin by ID, or None if not found."""
    admin = admins_store.get(admin_id)
    return deepcopy(admin) if admin else None


def get_admin_by_email(email: str) -> Optional[dict]:
    """Fetch a single admin by normalized email, or None if not found."""
    target = email.strip().lower()
    for admin in admins_store.values():
        if admin["email"] == target:
            return deepcopy(admin)
    return None


def update_admin(admin_id: int, updated_data: dict) -> Optional[dict]:
    """Apply partial updates to an existing admin account."""
    if admin_id not in admins_store:
        return None
    payload = deepcopy(updated_data)
    if "email" in payload and payload["email"] is not None:
        payload["email"] = payload["email"].strip().lower()
    admins_store[admin_id].update(payload)
    return deepcopy(admins_store[admin_id])


def delete_admin(admin_id: int) -> Optional[dict]:
    """Delete an admin account by ID and return the deleted record."""
    removed = admins_store.pop(admin_id, None)
    return deepcopy(removed) if removed else None


# ---------------------------------------------------------------------------
# Student repository operations (reuses app.repository.repository)
# ---------------------------------------------------------------------------

def list_student_records() -> list[dict]:
    """Return copies of all student accounts from the shared user store."""
    return [deepcopy(user) for user in _get_all_student_users()]


def get_student_record(student_id: int) -> Optional[dict]:
    """Fetch a single student account by ID."""
    user = _get_student_user_by_id(student_id)
    return deepcopy(user) if user else None


def update_student_record(student_id: int, updated_data: dict) -> Optional[dict]:
    """Update a student record by ID."""
    updated = _update_student_user(student_id, deepcopy(updated_data))
    return deepcopy(updated) if updated else None


def delete_student_record(student_id: int) -> Optional[dict]:
    """Delete a student record by ID."""
    removed = _delete_student_user(student_id)
    return deepcopy(removed) if removed else None


# ---------------------------------------------------------------------------
# Event repository operations (reuses Executive.repository.repository)
# ---------------------------------------------------------------------------

def list_event_records() -> list[dict]:
    """Return copies of all events from the shared event store."""
    return _get_all_exec_events()


def get_event_record(event_id: str) -> Optional[dict]:
    """Fetch a single event by ID."""
    return _get_exec_event_by_id(event_id)


def update_event_record(event_id: str, updated_data: dict) -> Optional[dict]:
    """Apply partial updates to an event."""
    return _update_exec_event(event_id, updated_data)


def delete_event_record(event_id: str) -> Optional[dict]:
    """Delete an event by ID."""
    return _delete_exec_event(event_id)


# ---------------------------------------------------------------------------
# Audit log repository operations
# ---------------------------------------------------------------------------

def record_audit_log(entry: dict) -> dict:
    """Append an immutable admin audit log entry and return a copy."""
    global _audit_log_id_counter

    log_entry = {
        "id": _audit_log_id_counter,
        "admin_id": entry["admin_id"],
        "admin_email": entry["admin_email"],
        "action": entry["action"],
        "target_type": entry["target_type"],
        "target_id": str(entry["target_id"]),
        "details": entry["details"],
        "timestamp": _utc_now_iso(),
    }
    _audit_log_id_counter += 1
    audit_logs_store.append(log_entry)
    return deepcopy(log_entry)


def get_audit_logs(
    target_type: Optional[str] = None,
    limit: int = 100,
) -> list[dict]:
    """Return audit logs newest-first, optionally filtered by target_type."""
    logs = audit_logs_store
    if target_type:
        target = target_type.strip().lower()
        logs = [log for log in logs if log["target_type"].lower() == target]
    return [deepcopy(log) for log in reversed(logs[-limit:])]
