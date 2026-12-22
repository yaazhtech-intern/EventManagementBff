
from fastapi import APIRouter, HTTPException

from ..model.usermodel import (
    UserCreate,
    UserLogin,
    UserUpdate,
    UserResponse
)

from ..service.userservice import (
    register_user,
    login_user,
    list_users,
    find_user,
    find_user_by_student_id,
    edit_user,
    remove_user
)

router = APIRouter()


# POST - SIGN UP
@router.post("/signup", response_model=UserResponse)
def signup(user: UserCreate):

    result = register_user(user)

    if isinstance(result, dict) and "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    return result

# POST - SIGN IN
@router.post("/signin")
def signin(user: UserLogin):

    result = login_user(user)

    if isinstance(result, dict) and "error" in result:
        raise HTTPException(
            status_code=401,
            detail=result["error"]
        )

    return result


# GET - ALL STUDENTS
@router.get("/users", response_model=list[UserResponse])
def get_users():

    return list_users()


# GET - STUDENT BY USER ID
@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: str):

    user = find_user(user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user


# GET - STUDENT BY COLLEGE STUDENT ID
@router.get("/students/{student_id}", response_model=UserResponse)
def get_student(student_id: str):

    user = find_user_by_student_id(student_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return user


# PUT - UPDATE STUDENT DETAILS
@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: str, user: UserUpdate):

    result = edit_user(user_id, user)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if isinstance(result, dict) and "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    return result


# DELETE - DELETE STUDENT
@router.delete("/users/{user_id}")
def delete_user(user_id: str):

    result = remove_user(user_id)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return {
        "message": "Student account deleted successfully"
    }
