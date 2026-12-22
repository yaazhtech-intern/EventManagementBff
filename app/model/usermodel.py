

from pydantic import BaseModel, EmailStr
from typing import Optional


# SIGN UP SCHEMA
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

    # College details
    student_id: str
    college_id: str
    college_name: str
    department: str
    course: str
    current_year: str
    graduation_year: int
    phone: str


# SIGN IN SCHEMA
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# UPDATE USER SCHEMA
class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None

    # College details
    student_id: Optional[str] = None
    college_id: Optional[str] = None
    college_name: Optional[str] = None
    department: Optional[str] = None
    course: Optional[str] = None
    current_year: Optional[str] = None
    graduation_year: Optional[int] = None
    phone: Optional[str] = None


# RESPONSE SCHEMA
class UserResponse(BaseModel):
    user_id: str
    name: str
    email: EmailStr

    # College details
    student_id: str
    college_id: str
    college_name: str
    department: str
    course: str
    current_year: str
    graduation_year: int
    phone: str
    created_at: Optional[str] = None


