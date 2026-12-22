from datetime import date as DateType
from typing import Optional

from ..model.model import EventCreate, EventUpdate
from ..repository.repository import (
    FEST_FIRST_DATE,
    create_event,
    delete_event,
    get_all_events,
    get_event_by_id,
    update_event,
)

_FEST_START = DateType.fromisoformat(FEST_FIRST_DATE)


def _format_day_label(event_date: DateType) -> str:
    return f"{event_date.strftime('%a')} {event_date.day} {event_date.strftime('%b')}"


def _format_price_label(min_price: int, tier_count: int) -> str:
    if min_price == 0 and tier_count == 1:
        return "Free"
    formatted = f"₹{min_price:,}"
    if tier_count > 1 or min_price > 0:
        return f"from {formatted}"
    return formatted


def _enrich_event(raw: dict) -> dict:
    """Compute BFF display fields (day, availability, pricing) from a stored event."""
    parsed_date = DateType.fromisoformat(raw["date"])
    day_num = (parsed_date - _FEST_START).days + 1
    capacity = raw["capacity"]
    sold = raw["sold"]
    seats_left = max(0, capacity - sold)
    fill_percentage = round((sold / capacity) * 100) if capacity > 0 else 0

    if seats_left == 0:
        availability_status = "out"
        availability_label = "Sold out"
    elif seats_left <= 40 or fill_percentage >= 90:
        availability_status = "low"
        availability_label = f"Only {seats_left} left"
    else:
        availability_status = "ok"
        availability_label = f"{seats_left} seats left"

    tiers = raw["tiers"]
    min_price = min(tier["price"] for tier in tiers)

    return {
        **raw,
        "day": day_num,
        "day_label": _format_day_label(parsed_date),
        "seats_left": seats_left,
        "fill_percentage": fill_percentage,
        "availability_status": availability_status,
        "availability_label": availability_label,
        "min_price": min_price,
        "price_label": _format_price_label(min_price, len(tiers)),
        "is_free": min_price == 0,
        "is_sold_out": seats_left == 0,
    }


def list_categories() -> list[str]:
    """Return distinct event categories prefixed with 'All'."""
    seen: list[str] = ["All"]
    for event in get_all_events():
        if event["category"] not in seen:
            seen.append(event["category"])
    return seen


def list_events(
    category: Optional[str] = None,
    day: Optional[int] = None,
    event_date: Optional[str] = None,
    search: Optional[str] = None,
    sort: str = "time",
) -> dict:
    """Fetch events with optional category, day/date, search, and sort filters."""
    all_enriched = [_enrich_event(ev) for ev in get_all_events()]
    categories = ["All"]
    for ev in all_enriched:
        if ev["category"] not in categories:
            categories.append(ev["category"])

    filtered = all_enriched

    if category and category.strip().lower() != "all":
        target_cat = category.strip().lower()
        filtered = [ev for ev in filtered if ev["category"].lower() == target_cat]

    if day is not None:
        filtered = [ev for ev in filtered if ev["day"] == day]

    if event_date:
        filtered = [ev for ev in filtered if ev["date"] == event_date]

    if search and search.strip():
        query = search.strip().lower()
        filtered = [
            ev
            for ev in filtered
            if query in (
                f"{ev['name']} {ev['venue']} {ev['category']} {ev['description']}".lower()
            )
        ]

    if sort == "price":
        filtered.sort(key=lambda ev: (ev["min_price"], ev["date"], ev["time"]))
    elif sort == "seats":
        filtered.sort(key=lambda ev: (ev["seats_left"], ev["date"], ev["time"]))
    else:
        filtered.sort(key=lambda ev: (ev["date"], ev["time"]))

    return {
        "total": len(filtered),
        "categories": categories,
        "events": filtered,
    }


def find_event(event_id: str) -> Optional[dict]:
    """Return full enriched details for a single event, or None."""
    raw = get_event_by_id(event_id)
    return _enrich_event(raw) if raw else None


def publish_event(event_data: EventCreate) -> dict:
    """Create and persist a new event submitted from the executive desk."""
    payload = {
        "name": event_data.name,
        "category": event_data.category,
        "date": event_data.date.isoformat(),
        "time": event_data.time,
        "venue": event_data.venue,
        "capacity": event_data.capacity,
        "description": event_data.description,
        "tiers": [tier.model_dump() for tier in event_data.tiers],
    }
    created = create_event(payload)
    return _enrich_event(created)


def edit_event(event_id: str, event_data: EventUpdate) -> Optional[dict]:
    """Update an existing event; returns {'error': ...} on invalid capacity/sold."""
    existing = get_event_by_id(event_id)
    if not existing:
        return None

    updated_fields = event_data.model_dump(exclude_unset=True)
    if "date" in updated_fields and updated_fields["date"] is not None:
        updated_fields["date"] = updated_fields["date"].isoformat()

    new_capacity = updated_fields.get("capacity", existing["capacity"])
    new_sold = updated_fields.get("sold", existing["sold"])
    if new_sold > new_capacity:
        return {"error": "Sold tickets cannot exceed total capacity"}

    updated = update_event(event_id, updated_fields)
    return _enrich_event(updated) if updated else None


def remove_event(event_id: str) -> Optional[dict]:
    """Delete an event and return its details, or None if not found."""
    deleted = delete_event(event_id)
    return _enrich_event(deleted) if deleted else None


def get_executive_summary() -> dict:
    """Aggregate live metrics for the executive dashboard."""
    all_events = get_all_events()
    total_events = len(all_events)
    custom_events = sum(1 for ev in all_events if ev["is_custom"])
    seeded_events = total_events - custom_events
    total_seats = sum(ev["capacity"] for ev in all_events)
    total_booked = sum(ev["sold"] for ev in all_events)

    return {
        "total_events": total_events,
        "seeded_events": seeded_events,
        "custom_events": custom_events,
        "total_seats": total_seats,
        "total_booked": total_booked,
        "seats_available": max(0, total_seats - total_booked),
        "categories": list_categories(),
    }
