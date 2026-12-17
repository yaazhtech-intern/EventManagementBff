from datetime import date as DateType
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class TicketTier(BaseModel):
    """Ticket tier and price (price = 0 indicates free entry)."""

    name: str = Field(..., min_length=1, max_length=60)
    price: int = Field(..., ge=0, le=100000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Ticket tier name cannot be empty")
        return cleaned


class EventCreate(BaseModel):
    """Schema used by the executive backend to publish a new event."""

    name: str = Field(..., min_length=3, max_length=120)
    category: str = Field(..., min_length=2, max_length=50)
    date: DateType
    time: str = Field(..., pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    venue: str = Field(..., min_length=2, max_length=120)
    capacity: int = Field(..., ge=1, le=5000)
    description: str = Field(default="Details coming soon.", max_length=300)
    tiers: list[TicketTier] = Field(..., min_length=1, max_length=5)

    @field_validator("name", "category", "venue", "description")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Category must be at least 2 characters")
        return cleaned[0].upper() + cleaned[1:]

    @field_validator("description")
    @classmethod
    def default_description_if_empty(cls, value: str) -> str:
        return value or "Details coming soon."

    @field_validator("tiers")
    @classmethod
    def unique_tier_names(cls, tiers: list[TicketTier]) -> list[TicketTier]:
        names = [tier.name.lower() for tier in tiers]
        if len(set(names)) != len(names):
            raise ValueError("Ticket tier names must be unique")
        return tiers


class EventUpdate(BaseModel):
    """Schema used by the executive backend to update an existing event."""

    name: Optional[str] = Field(default=None, min_length=3, max_length=120)
    category: Optional[str] = Field(default=None, min_length=2, max_length=50)
    date: Optional[DateType] = None
    time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    venue: Optional[str] = Field(default=None, min_length=2, max_length=120)
    capacity: Optional[int] = Field(default=None, ge=1, le=5000)
    sold: Optional[int] = Field(default=None, ge=0, le=5000)
    description: Optional[str] = Field(default=None, max_length=300)
    tiers: Optional[list[TicketTier]] = Field(default=None, min_length=1, max_length=5)

    @field_validator("name", "category", "venue", "description")
    @classmethod
    def strip_optional_text(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if value is not None else None

    @field_validator("category")
    @classmethod
    def normalize_optional_category(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        if len(value) < 2:
            raise ValueError("Category must be at least 2 characters")
        return value[0].upper() + value[1:]

    @field_validator("tiers")
    @classmethod
    def unique_optional_tier_names(
        cls, tiers: Optional[list[TicketTier]]
    ) -> Optional[list[TicketTier]]:
        if tiers is not None:
            names = [tier.name.lower() for tier in tiers]
            if len(set(names)) != len(names):
                raise ValueError("Ticket tier names must be unique")
        return tiers


class EventResponse(BaseModel):
    """Full event details returned to the frontend and executive dashboard."""

    id: str
    name: str
    category: str
    date: str
    day: int
    day_label: str
    time: str
    venue: str
    capacity: int
    sold: int
    seats_left: int
    fill_percentage: int
    availability_status: str
    availability_label: str
    min_price: int
    price_label: str
    is_free: bool
    is_sold_out: bool
    description: str
    tiers: list[TicketTier]
    is_custom: bool


class EventListResponse(BaseModel):
    """Response payload for listing and filtering events."""

    total: int
    categories: list[str]
    events: list[EventResponse]


class ExecutiveSummaryResponse(BaseModel):
    """Executive overview metrics across all live events."""

    total_events: int
    seeded_events: int
    custom_events: int
    total_seats: int
    total_booked: int
    seats_available: int
    categories: list[str]
