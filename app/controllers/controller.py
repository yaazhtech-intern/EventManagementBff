from fastapi import APIRouter, HTTPException

from ..model.model import (
    UserCreate,
    UserLogin,
    UserUpdate,
    UserResponse
)

from ..service.service import (
    register_user,
    login_user,
    list_users,
    find_user,
    edit_user,
    remove_user
)

router = APIRouter()

# POST - SIGN UP
@router.post("/signup", response_model=UserResponse)
def signup(user: UserCreate):

    result = register_user(user)

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    return result


# POST - SIGN IN
@router.post("/signin")
def signin(user: UserLogin):

    result = login_user(user)

    if "error" in result:
        raise HTTPException(
            status_code=401,
            detail=result["error"]
        )

    return result


# GET - ALL USERS
@router.get("/users", response_model=list[UserResponse])
def get_users():

    return list_users()


# GET - USER BY ID
@router.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int):

    user = find_user(user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user


# PUT - UPDATE USER
@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user: UserUpdate):

    result = edit_user(user_id, user)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return result


# DELETE - DELETE USER
@router.delete("/users/{user_id}")
def delete_user(user_id: int):

    result = remove_user(user_id)

    if not result:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return {
        "message": "User deleted successfully"
    }

