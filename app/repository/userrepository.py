import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from boto3.dynamodb.conditions import Key

from db import dynamodb

USERS_TABLE = os.getenv("USERS_TABLE", "Users")

ALLOWED_UPDATE_FIELDS = (
    "name",
    "email",
    "password",
    "student_id",
    "college_id",
    "college_name",
    "department",
    "course",
    "current_year",
    "graduation_year",
    "phone",
)


def _get_table():
    return dynamodb.Table(USERS_TABLE)


def _normalize_item(item: dict | None) -> dict | None:
    if not item:
        return None
    normalized = {}
    for key, value in item.items():
        if isinstance(value, Decimal):
            normalized[key] = int(value) if value % 1 == 0 else float(value)
        else:
            normalized[key] = value
    return normalized


# CREATE USER
def create_user(user_data: dict) -> dict:
    user = {
        "user_id": f"USR-{uuid.uuid4().hex[:8].upper()}",
        "name": user_data["name"],
        "email": user_data["email"],
        "password": user_data["password"],
        "student_id": user_data.get("student_id"),
        "college_id": user_data.get("college_id"),
        "college_name": user_data.get("college_name"),
        "department": user_data.get("department"),
        "course": user_data.get("course"),
        "current_year": user_data.get("current_year"),
        "graduation_year": user_data.get("graduation_year"),
        "phone": user_data.get("phone"),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _get_table().put_item(Item=user)
    return user


# GET ALL USERS
def get_all_users() -> list[dict]:
    table = _get_table()
    response = table.scan()
    items = response.get("Items", [])
    while "LastEvaluatedKey" in response:
        response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
        items.extend(response.get("Items", []))
    return [_normalize_item(item) for item in items]


# GET USER BY ID
def get_user_by_id(user_id: str) -> dict | None:
    response = _get_table().get_item(Key={"user_id": user_id})
    return _normalize_item(response.get("Item"))


# GET USER BY EMAIL
def get_user_by_email(email: str) -> dict | None:
    response = _get_table().query(
        IndexName="email-index",
        KeyConditionExpression=Key("email").eq(email),
        Limit=1,
    )
    items = response.get("Items", [])
    return _normalize_item(items[0]) if items else None


# GET USER BY STUDENT ID
def get_user_by_student_id(student_id: str) -> dict | None:
    response = _get_table().query(
        IndexName="student_id-index",
        KeyConditionExpression=Key("student_id").eq(student_id),
        Limit=1,
    )
    items = response.get("Items", [])
    return _normalize_item(items[0]) if items else None


# UPDATE USER
def update_user(user_id: str, updated_data: dict) -> dict | None:
    updates = {
        key: value
        for key, value in updated_data.items()
        if key in ALLOWED_UPDATE_FIELDS
    }
    if not updates:
        return get_user_by_id(user_id)

    expr_names = {}
    expr_values = {}
    set_clauses = []
    for idx, (key, value) in enumerate(updates.items()):
        name_token = f"#f{idx}"
        val_token = f":v{idx}"
        expr_names[name_token] = key
        expr_values[val_token] = value
        set_clauses.append(f"{name_token} = {val_token}")

    response = _get_table().update_item(
        Key={"user_id": user_id},
        UpdateExpression="SET " + ", ".join(set_clauses),
        ExpressionAttributeNames=expr_names,
        ExpressionAttributeValues=expr_values,
        ConditionExpression="attribute_exists(user_id)",
        ReturnValues="ALL_NEW",
    )
    return _normalize_item(response.get("Attributes"))


# DELETE USER
def delete_user(user_id: str) -> dict | None:
    response = _get_table().delete_item(
        Key={"user_id": user_id},
        ReturnValues="ALL_OLD",
    )
    return _normalize_item(response.get("Attributes"))
