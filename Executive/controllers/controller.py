from datetime import date as DateType
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Query, status

from ..model.model import (
    EventCreate,
    EventListResponse,
    EventResponse,
    EventUpdate,
    ExecutiveSummaryResponse,
)
from ..service.service import (
    edit_event,
    find_event,
    get_executive_summary,
    list_categories,
    list_events,
    publish_event,
    remove_event,
)

router = APIRouter(tags=["Executive & Events"])


# GET - ALL EVENTS (with optional category, day, date, search, sort)
@router.get("/events", response_model=EventListResponse)
def get_events(
    category: Optional[str] = Query(default=None, description="Filter by event category (e.g. Music, Tech)"),
    day: Optional[int] = Query(default=None, ge=1, description="Filter by fest day number (1, 2, 3)"),
    date: Optional[DateType] = Query(default=None, description="Filter by event date (YYYY-MM-DD)"),
    search: Optional[str] = Query(default=None, description="Search in name, venue, category, or description"),
    sort: Literal["time", "price", "seats"] = Query(default="time", description="Sort order"),
):
    return list_events(
        category=category,
        day=day,
        event_date=date.isoformat() if date else None,
        search=search,
        sort=sort,
    )


# GET - EVENT CATEGORIES
@router.get("/events/categories", response_model=list[str])
def get_event_categories():
    return list_categories()


# GET - SINGLE EVENT DETAILS BY ID
@router.get("/events/{event_id}", response_model=EventResponse)
def get_event_details(event_id: str):
    event = find_event(event_id)
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    return event


# GET - EXECUTIVE DASHBOARD SUMMARY
@router.get("/executive/summary", response_model=ExecutiveSummaryResponse)
def executive_summary():
    return get_executive_summary()


# GET - EXECUTIVE LIST EVENTS
@router.get("/executive/events", response_model=EventListResponse)
def executive_get_events(
    category: Optional[str] = Query(default=None),
    day: Optional[int] = Query(default=None, ge=1),
    date: Optional[DateType] = Query(default=None),
    search: Optional[str] = Query(default=None),
    sort: Literal["time", "price", "seats"] = Query(default="time"),
):
    return list_events(
        category=category,
        day=day,
        event_date=date.isoformat() if date else None,
        search=search,
        sort=sort,
    )


# POST - EXECUTIVE CREATE / PUBLISH EVENT
@router.post(
    "/executive/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def executive_create_event(event: EventCreate):
    return publish_event(event)


# PUT - EXECUTIVE UPDATE EVENT DETAILS
@router.put("/executive/events/{event_id}", response_model=EventResponse)
def executive_update_event(event_id: str, event: EventUpdate):
    result = edit_event(event_id, event)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"],
        )
    return result


# DELETE - EXECUTIVE REMOVE EVENT
@router.delete("/executive/events/{event_id}")
def executive_delete_event(event_id: str):
    deleted = remove_event(event_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    return {
        "message": "Event deleted successfully",
        "event": deleted,
    }
