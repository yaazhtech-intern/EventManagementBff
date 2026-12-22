"""Test-only stand-ins for the sibling application packages.

The uploaded Admin folder references the main application's `app` and
`Executive` packages. Those packages were not included in Admin.zip, so these
small stand-ins let the Admin API tests run independently without changing
production imports or pretending to test the missing packages.
"""
import os
import sys
import types

os.environ.setdefault("AUTH_SECRET_KEY", "test-only-secret-key-change-before-deployment")
from datetime import date as DateType

from pydantic import BaseModel, ConfigDict


def _module(name):
    module = types.ModuleType(name)
    sys.modules[name] = module
    return module


# Student repository dependency (normally supplied by the main application).
for name in ("app", "app.repository"):
    if name not in sys.modules:
        _module(name)
app_repo = _module("app.repository.repository")
_students = {}

def _get_all_users():
    return list(_students.values())

def _get_user_by_id(student_id):
    return _students.get(student_id)

def _update_user(student_id, data):
    if student_id not in _students:
        return None
    _students[student_id].update(data)
    return _students[student_id]

def _delete_user(student_id):
    return _students.pop(student_id, None)

app_repo.get_all_users = _get_all_users
app_repo.get_user_by_id = _get_user_by_id
app_repo.update_user = _update_user
app_repo.delete_user = _delete_user

# Executive event models and repository/service dependencies.
for name in ("Executive", "Executive.model", "Executive.repository", "Executive.service"):
    if name not in sys.modules:
        _module(name)
exec_model = _module("Executive.model.model")

class EventUpdate(BaseModel):
    model_config = ConfigDict(extra="allow")
    date: DateType | None = None
    capacity: int | None = None
    sold: int | None = None

class EventResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str | None = None
    name: str | None = None
    category: str | None = None

class EventListResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

exec_model.EventUpdate = EventUpdate
exec_model.EventResponse = EventResponse
exec_model.EventListResponse = EventListResponse

exec_repo = _module("Executive.repository.repository")
_events = {}
exec_repo.get_all_events = lambda: list(_events.values())
exec_repo.get_event_by_id = lambda event_id: _events.get(event_id)
def _update_event(event_id, data):
    if event_id not in _events:
        return None
    _events[event_id].update(data)
    return _events[event_id]
def _delete_event(event_id):
    return _events.pop(event_id, None)
exec_repo.update_event = _update_event
exec_repo.delete_event = _delete_event

exec_service = _module("Executive.service.service")
exec_service._enrich_event = lambda event: event
exec_service.list_events = lambda **kwargs: {"events": list(_events.values()), "total": len(_events)}

import pytest

@pytest.fixture(autouse=True)
def clear_test_stores():
    _students.clear()
    _events.clear()
    yield
    _students.clear()
    _events.clear()

@pytest.fixture
def student_store():
    return _students

@pytest.fixture
def event_store():
    return _events
