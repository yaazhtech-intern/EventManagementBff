
# Temporary user storage
users = {}

user_id_counter = 1


# CREATE USER
def create_user(user_data):

    global user_id_counter

    user = {
        "id": user_id_counter,
        "name": user_data["name"],
        "email": user_data["email"],
        "password": user_data["password"]
    }

    users[user_id_counter] = user

    user_id_counter += 1

    return user


# GET ALL USERS
def get_all_users():

    return list(users.values())


# GET USER BY ID
def get_user_by_id(user_id):

    return users.get(user_id)


# GET USER BY EMAIL
def get_user_by_email(email):

    for user in users.values():

        if user["email"] == email:
            return user

    return None


# UPDATE USER
def update_user(user_id, updated_data):

    if user_id not in users:
        return None

    users[user_id].update(updated_data)

    return users[user_id]


# DELETE USER
def delete_user(user_id):

    if user_id not in users:
        return None

    return users.pop(user_id)
