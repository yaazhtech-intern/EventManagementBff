
from pydantic import BaseModel
from typing import Optional


# Sign Up Schema
class UserCreate(BaseModel):
    name: str
    email: str
    password: str


# Sign In Schema
class UserLogin(BaseModel):
    email: str
    password: str


# Update User Schema
class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None


# Response Schema
class UserResponse(BaseModel):
    id: int
    name: str
    email: str

