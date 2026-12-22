from copy import deepcopy
from typing import Optional

FEST_FIRST_DATE = "2027-02-12"

# Pre-seeded Tarang 2027 events matching the frontend catalog
_SEED_EVENTS: list[dict] = [
    {
        "id": "e1",
        "name": "Opening Night: Live Band Showdown",
        "category": "Music",
        "date": "2027-02-12",
        "time": "18:00",
        "venue": "Open Air Theatre",
        "capacity": 900,
        "sold": 742,
        "tiers": [{"name": "General", "price": 250}, {"name": "Front section", "price": 450}],
        "description": "Six college bands, one trophy. Doors open at 17:00.",
        "is_custom": False,
    },
    {
        "id": "e2",
        "name": "Hack the Campus",
        "category": "Tech",
        "date": "2027-02-12",
        "time": "10:00",
        "venue": "IT Block, Lab 3",
        "capacity": 120,
        "sold": 96,
        "tiers": [{"name": "Team of 4", "price": 400}],
        "description": "A 12 hour build sprint. Problem statements are released at the start.",
        "is_custom": False,
    },
    {
        "id": "e3",
        "name": "Classical Dance Recital",
        "category": "Dance",
        "date": "2027-02-12",
        "time": "15:30",
        "venue": "Main Auditorium",
        "capacity": 500,
        "sold": 310,
        "tiers": [{"name": "Standard", "price": 100}, {"name": "Premium", "price": 200}],
        "description": "Bharatanatyam and Kuchipudi solos by invited alumni.",
        "is_custom": False,
    },
    {
        "id": "e4",
        "name": "Street Play Circuit",
        "category": "Drama",
        "date": "2027-02-12",
        "time": "12:00",
        "venue": "Central Quad",
        "capacity": 400,
        "sold": 120,
        "tiers": [{"name": "Entry", "price": 0}],
        "description": "Eight teams perform on a social theme. Free entry, booking holds your spot.",
        "is_custom": False,
    },
    {
        "id": "e5",
        "name": "Inter-college Dance Battle",
        "category": "Dance",
        "date": "2027-02-13",
        "time": "17:00",
        "venue": "Open Air Theatre",
        "capacity": 900,
        "sold": 880,
        "tiers": [{"name": "General", "price": 200}, {"name": "Front section", "price": 350}],
        "description": "Crews from 14 colleges compete in freestyle and choreography rounds.",
        "is_custom": False,
    },
    {
        "id": "e6",
        "name": "AI in Practice Workshop",
        "category": "Workshops",
        "date": "2027-02-13",
        "time": "10:30",
        "venue": "Seminar Hall B",
        "capacity": 80,
        "sold": 41,
        "tiers": [{"name": "Participant", "price": 300}],
        "description": "A hands-on session on building small ML apps. Bring a laptop.",
        "is_custom": False,
    },
    {
        "id": "e7",
        "name": "Battle of Bands: Finals",
        "category": "Music",
        "date": "2027-02-13",
        "time": "19:30",
        "venue": "Open Air Theatre",
        "capacity": 900,
        "sold": 560,
        "tiers": [{"name": "General", "price": 300}, {"name": "Front section", "price": 500}],
        "description": "The top three bands from day one play full sets.",
        "is_custom": False,
    },
    {
        "id": "e8",
        "name": "Esports Arena: Valorant",
        "category": "Gaming",
        "date": "2027-02-13",
        "time": "11:00",
        "venue": "Library Annex",
        "capacity": 160,
        "sold": 90,
        "tiers": [{"name": "Squad of 5", "price": 500}, {"name": "Spectator", "price": 50}],
        "description": "Double elimination bracket. Spectators get a reserved seating zone.",
        "is_custom": False,
    },
    {
        "id": "e9",
        "name": "Sketch and Mural Jam",
        "category": "Art",
        "date": "2027-02-13",
        "time": "14:00",
        "venue": "Design Studio",
        "capacity": 60,
        "sold": 22,
        "tiers": [{"name": "Participant", "price": 150}],
        "description": "Paint a section of the new campus wall. Materials are provided.",
        "is_custom": False,
    },
    {
        "id": "e10",
        "name": "Stand-up Comedy Night",
        "category": "Drama",
        "date": "2027-02-14",
        "time": "18:30",
        "venue": "Main Auditorium",
        "capacity": 500,
        "sold": 488,
        "tiers": [{"name": "Standard", "price": 250}, {"name": "Premium", "price": 400}],
        "description": "Three headliners and a student open mic.",
        "is_custom": False,
    },
    {
        "id": "e11",
        "name": "Founders Talk: Campus to Startup",
        "category": "Talks",
        "date": "2027-02-14",
        "time": "11:00",
        "venue": "Seminar Hall A",
        "capacity": 200,
        "sold": 75,
        "tiers": [{"name": "Entry", "price": 0}],
        "description": "Alumni founders discuss early mistakes, funding and hiring.",
        "is_custom": False,
    },
    {
        "id": "e12",
        "name": "Closing Concert",
        "category": "Music",
        "date": "2027-02-14",
        "time": "20:00",
        "venue": "Open Air Theatre",
        "capacity": 1200,
        "sold": 1010,
        "tiers": [{"name": "General", "price": 400}, {"name": "Front section", "price": 800}],
        "description": "A headline act and a fireworks finish.",
        "is_custom": False,
    },
    {
        "id": "e13",
        "name": "Photo Walk and Reel Contest",
        "category": "Art",
        "date": "2027-02-14",
        "time": "09:30",
        "venue": "Campus Gate 2",
        "capacity": 70,
        "sold": 70,
        "tiers": [{"name": "Participant", "price": 100}],
        "description": "A guided walk followed by a two hour edit challenge.",
        "is_custom": False,
    },
]

# In-memory event storage
events_store: dict[str, dict] = {item["id"]: deepcopy(item) for item in _SEED_EVENTS}
_custom_id_counter = 1


def create_event(event_data: dict) -> dict:
    """Persist a new executive-created event and return a copy."""
    global _custom_id_counter

    event_id = f"c{_custom_id_counter}"
    while event_id in events_store:
        _custom_id_counter += 1
        event_id = f"c{_custom_id_counter}"
    _custom_id_counter += 1

    record = {
        "id": event_id,
        "name": event_data["name"],
        "category": event_data["category"],
        "date": event_data["date"],
        "time": event_data["time"],
        "venue": event_data["venue"],
        "capacity": event_data["capacity"],
        "sold": 0,
        "tiers": deepcopy(event_data["tiers"]),
        "description": event_data["description"],
        "is_custom": True,
    }
    events_store[event_id] = record
    return deepcopy(record)


def get_all_events() -> list[dict]:
    """Return copies of all stored events."""
    return [deepcopy(event) for event in events_store.values()]


def get_event_by_id(event_id: str) -> Optional[dict]:
    """Fetch a single event by its ID, or None if not found."""
    event = events_store.get(event_id)
    return deepcopy(event) if event else None


def update_event(event_id: str, updated_data: dict) -> Optional[dict]:
    """Apply partial updates to an existing event and return the updated record."""
    if event_id not in events_store:
        return None
    events_store[event_id].update(deepcopy(updated_data))
    return deepcopy(events_store[event_id])


def delete_event(event_id: str) -> Optional[dict]:
    """Remove an event by ID and return the deleted record, or None if missing."""
    removed = events_store.pop(event_id, None)
    return deepcopy(removed) if removed else None
