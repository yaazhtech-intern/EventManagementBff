from ..repository.repository import (
    create_user,
    get_all_users,
    get_user_by_id,
    get_user_by_email,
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

    hashed_password = password_hash.hash(user_data.password)

    new_user = {
        "name": user_data.name,
        "email": user_data.email,
        "password": hashed_password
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
        "user_id": user["id"]
    }


# GET USERS
def list_users():

    return get_all_users()


# GET USER BY ID
def find_user(user_id):

    return get_user_by_id(user_id)


# UPDATE USER
def edit_user(user_id, user_data):

    user = get_user_by_id(user_id)

    if not user:
        return None

    updated_data = user_data.model_dump(exclude_unset=True)

    if "password" in updated_data:
        updated_data["password"] = password_hash.hash(
            updated_data["password"]
        )

    return update_user(user_id, updated_data)


# DELETE USER
def remove_user(user_id):

    return delete_user(user_id)

