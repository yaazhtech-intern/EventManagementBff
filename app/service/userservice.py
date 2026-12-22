
from ..repository.userrepository import (
    create_user,
    get_all_users,
    get_user_by_id,
    get_user_by_email,
    get_user_by_student_id,
    update_user,
    delete_user
)

from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()


# SIGN UP
def register_user(user_data):

    existing_user = get_user_by_email(user_data.email)

    if existing_user:
        return {"error": "Email already registered"}

    existing_student = get_user_by_student_id(
        user_data.student_id
    )

    if existing_student:
        return {"error": "Student ID already registered"}

    hashed_password = password_hash.hash(user_data.password)

    new_user = {
        "name": user_data.name,
        "email": user_data.email,
        "password": hashed_password,

        # College details
        "student_id": user_data.student_id,
        "college_id": user_data.college_id,
        "college_name": user_data.college_name,
        "department": user_data.department,
        "course": user_data.course,
        "current_year": user_data.current_year,
        "graduation_year": user_data.graduation_year,
        "phone": user_data.phone
    }

    return create_user(new_user)


# SIGN IN
def login_user(user_data):

    user = get_user_by_email(user_data.email)

    if not user:
        return {"error": "Invalid email or password"}

    if not password_hash.verify(
        user_data.password,
        user["password"]
    ):
        return {"error": "Invalid email or password"}

    return {
        "message": "Login successful",
        "user_id": user["user_id"]
    }


# GET ALL USERS
def list_users():

    return get_all_users()


# GET USER BY ID
def find_user(user_id):

    return get_user_by_id(user_id)


# GET USER BY STUDENT ID
def find_user_by_student_id(student_id):

    return get_user_by_student_id(student_id)


# UPDATE USER
def edit_user(user_id, user_data):

    user = get_user_by_id(user_id)

    if not user:
        return None

    updated_data = user_data.model_dump(exclude_unset=True)

    # Hash password if updated
    if "password" in updated_data:

        updated_data["password"] = password_hash.hash(
            updated_data["password"]
        )

    # Check duplicate email
    if "email" in updated_data:

        existing_user = get_user_by_email(
            updated_data["email"]
        )

        if existing_user and existing_user["user_id"] != user_id:
            return {"error": "Email already registered"}

    # Check duplicate student ID
    if "student_id" in updated_data:

        existing_student = get_user_by_student_id(
            updated_data["student_id"]
        )

        if existing_student and existing_student["user_id"] != user_id:
            return {"error": "Student ID already registered"}

    return update_user(user_id, updated_data)


# DELETE USER
def remove_user(user_id):

    return delete_user(user_id)
