
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..model.model import (
    AdminLogin,
    AdminCreate,
    AdminUpdate,
    AdminLoginResponse,
    AdminResponse,
    StudentListResponse,
    StudentResponse,
    AdminDashboardResponse,
    AuditLogListResponse,
    EventUpdate,
    EventResponse,
)

from ..service.service import (
    seed_default_admin,
    authenticate_admin,
    get_authenticated_admin,
    register_admin,
    list_admins,
    edit_admin,
    remove_admin,
    list_students,
    find_student,
    remove_student,
    list_admin_events,
    find_admin_event,
    edit_admin_event,
    remove_admin_event,
    get_admin_dashboard,
    list_audit_logs,
)


router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)

security = HTTPBearer()


# --------------------------------------------------
# Authentication
# --------------------------------------------------

def get_current_admin(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    try:
        return get_authenticated_admin(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc)
        )


def get_super_admin(
    admin: dict = Depends(get_current_admin)
):
    if admin["role"] != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin access required"
        )
    return admin


# --------------------------------------------------
# Admin Login
# --------------------------------------------------

@router.post("/login", response_model=AdminLoginResponse)
def admin_login(data: AdminLogin):

    result = authenticate_admin(
        email=data.email,
        password=data.password
    )

    if "error" in result:
        raise HTTPException(
            status_code=result["status_code"],
            detail=result["error"]
        )

    return result


# --------------------------------------------------
# Admin Management
# --------------------------------------------------

@router.post("/create", response_model=AdminResponse)
def create_admin_account(
    data: AdminCreate,
    current_admin: dict = Depends(get_super_admin)
):

    result = register_admin(current_admin, data)

    if "error" in result:
        raise HTTPException(
            status_code=result["status_code"],
            detail=result["error"]
        )

    return result


@router.get("/admins", response_model=list[AdminResponse])
def get_admin_accounts(
    current_admin: dict = Depends(get_super_admin)
):
    return list_admins()


@router.put("/admins/{admin_id}", response_model=AdminResponse)
def update_admin_account(
    admin_id: int,
    data: AdminUpdate,
    current_admin: dict = Depends(get_super_admin)
):

    result = edit_admin(current_admin, admin_id, data)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Admin not found"
        )

    if "error" in result:
        raise HTTPException(
            status_code=result["status_code"],
            detail=result["error"]
        )

    return result


@router.delete("/admins/{admin_id}", response_model=AdminResponse)
def delete_admin_account(
    admin_id: int,
    current_admin: dict = Depends(get_super_admin)
):

    result = remove_admin(current_admin, admin_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Admin not found"
        )

    if "error" in result:
        raise HTTPException(
            status_code=result["status_code"],
            detail=result["error"]
        )

    return result


# --------------------------------------------------
# Student Management
# --------------------------------------------------

@router.get("/students", response_model=StudentListResponse)
def get_students(
    search: Optional[str] = None,
    current_admin: dict = Depends(get_current_admin)
):
    return list_students(search)


@router.get("/students/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: int,
    current_admin: dict = Depends(get_current_admin)
):

    result = find_student(student_id)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return result


@router.delete("/students/{student_id}")
def delete_student(
    student_id: int,
    current_admin: dict = Depends(get_current_admin)
):

    result = remove_student(current_admin, student_id)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return {
        "message": "Student deleted successfully",
        "student": result
    }


# --------------------------------------------------
# Event Management
# --------------------------------------------------

@router.get("/events")
def get_events(
    category: Optional[str] = None,
    day: Optional[int] = None,
    event_date: Optional[str] = None,
    search: Optional[str] = None,
    sort: str = "time",
    current_admin: dict = Depends(get_current_admin)
):

    return list_admin_events(
        category=category,
        day=day,
        event_date=event_date,
        search=search,
        sort=sort
    )


@router.get("/events/{event_id}", response_model=EventResponse)
def get_event(
    event_id: str,
    current_admin: dict = Depends(get_current_admin)
):

    result = find_admin_event(event_id)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return result


@router.put("/events/{event_id}", response_model=EventResponse)
def update_event(
    event_id: str,
    data: EventUpdate,
    current_admin: dict = Depends(get_current_admin)
):

    result = edit_admin_event(
        current_admin,
        event_id,
        data
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    if "error" in result:
        raise HTTPException(
            status_code=result["status_code"],
            detail=result["error"]
        )

    return result


@router.delete("/events/{event_id}", response_model=EventResponse)
def delete_event(
    event_id: str,
    current_admin: dict = Depends(get_current_admin)
):

    result = remove_admin_event(
        current_admin,
        event_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found"
        )

    return result


# --------------------------------------------------
# Dashboard
# --------------------------------------------------

@router.get("/dashboard", response_model=AdminDashboardResponse)
def admin_dashboard(
    current_admin: dict = Depends(get_current_admin)
):
    return get_admin_dashboard()


# --------------------------------------------------
# Audit Logs
# --------------------------------------------------

@router.get("/audit-logs", response_model=AuditLogListResponse)
def get_audit_logs(
    target_type: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=500),
    current_admin: dict = Depends(get_super_admin)
):

    return list_audit_logs(
        target_type=target_type,
        limit=limit
    )
