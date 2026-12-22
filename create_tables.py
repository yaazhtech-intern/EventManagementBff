import os
from datetime import datetime, timezone

from botocore.exceptions import ClientError

from db import dynamodb

USERS_TABLE = os.getenv("USERS_TABLE", "Users")
EVENTS_TABLE = os.getenv("EVENTS_TABLE", "Events")
REGISTRATIONS_TABLE = os.getenv("REGISTRATIONS_TABLE", "EventRegistrations")


def _existing_table_names() -> set[str]:
    return {table.name for table in dynamodb.tables.all()}


def _ensure_users_gsis(table) -> None:
    """Add email-index and student_id-index GSIs to Users if missing."""
    table.reload()
    existing_gsis = {
        gsi["IndexName"] for gsi in (table.global_secondary_indexes or [])
    }

    missing_indexes = []
    if "email-index" not in existing_gsis:
        missing_indexes.append(
            {
                "IndexName": "email-index",
                "AttributeName": "email",
            }
        )
    if "student_id-index" not in existing_gsis:
        missing_indexes.append(
            {
                "IndexName": "student_id-index",
                "AttributeName": "student_id",
            }
        )

    for index in missing_indexes:
        try:
            table.update(
                AttributeDefinitions=[
                    {"AttributeName": index["AttributeName"], "AttributeType": "S"}
                ],
                GlobalSecondaryIndexUpdates=[
                    {
                        "Create": {
                            "IndexName": index["IndexName"],
                            "KeySchema": [
                                {
                                    "AttributeName": index["AttributeName"],
                                    "KeyType": "HASH",
                                }
                            ],
                            "Projection": {"ProjectionType": "ALL"},
                        }
                    }
                ],
            )
            table.wait_until_exists()
            print(f"Added GSI {index['IndexName']} to {USERS_TABLE}")
        except ClientError as exc:
            print(f"Could not add GSI {index['IndexName']}: {exc}")


def create_users_table():
    existing = _existing_table_names()
    if USERS_TABLE in existing:
        table = dynamodb.Table(USERS_TABLE)
        print(f"{USERS_TABLE} table already exists")
        _ensure_users_gsis(table)
        return table

    table = dynamodb.create_table(
        TableName=USERS_TABLE,
        KeySchema=[{"AttributeName": "user_id", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "user_id", "AttributeType": "S"},
            {"AttributeName": "email", "AttributeType": "S"},
            {"AttributeName": "student_id", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "email-index",
                "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "student_id-index",
                "KeySchema": [{"AttributeName": "student_id", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    table.wait_until_exists()
    print(f"{USERS_TABLE} table created successfully!")
    return table


def create_events_table():
    existing = _existing_table_names()
    if EVENTS_TABLE in existing:
        print(f"{EVENTS_TABLE} table already exists")
        return dynamodb.Table(EVENTS_TABLE)

    table = dynamodb.create_table(
        TableName=EVENTS_TABLE,
        KeySchema=[{"AttributeName": "event_id", "KeyType": "HASH"}],
        AttributeDefinitions=[
            {"AttributeName": "event_id", "AttributeType": "S"},
            {"AttributeName": "college_id", "AttributeType": "S"},
            {"AttributeName": "event_date", "AttributeType": "S"},
            {"AttributeName": "organizer_id", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "college_id-index",
                "KeySchema": [
                    {"AttributeName": "college_id", "KeyType": "HASH"},
                    {"AttributeName": "event_date", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "organizer_id-index",
                "KeySchema": [{"AttributeName": "organizer_id", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    table.wait_until_exists()
    print(f"{EVENTS_TABLE} table created successfully!")
    return table


def create_registrations_table():
    existing = _existing_table_names()
    if REGISTRATIONS_TABLE in existing:
        print(f"{REGISTRATIONS_TABLE} table already exists")
        return dynamodb.Table(REGISTRATIONS_TABLE)

    table = dynamodb.create_table(
        TableName=REGISTRATIONS_TABLE,
        KeySchema=[
            {"AttributeName": "event_id", "KeyType": "HASH"},
            {"AttributeName": "user_id", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "event_id", "AttributeType": "S"},
            {"AttributeName": "user_id", "AttributeType": "S"},
            {"AttributeName": "registered_at", "AttributeType": "S"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "user_id-index",
                "KeySchema": [
                    {"AttributeName": "user_id", "KeyType": "HASH"},
                    {"AttributeName": "registered_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    table.wait_until_exists()
    print(f"{REGISTRATIONS_TABLE} table created successfully!")
    return table


def seed_sample_items(users_table, events_table, registrations_table) -> None:
    """Insert one sample item per empty table so all attributes appear in NoSQL Workbench."""
    now = datetime.now(timezone.utc).isoformat()

    if not users_table.scan(Limit=1).get("Items"):
        users_table.put_item(
            Item={
                "user_id": "USR-001",
                "name": "Aarav Sharma",
                "email": "aarav.sharma@college.edu",
                "password": "sample-hashed-password",
                "student_id": "STU2026001",
                "college_id": "COL001",
                "college_name": "ABC Institute of Technology",
                "department": "Computer Science",
                "course": "B.Tech",
                "current_year": "3rd Year",
                "graduation_year": 2027,
                "phone": "9876543210",
                "created_at": now,
            }
        )
        print(f"Seeded sample attributes into {USERS_TABLE}")

    if not events_table.scan(Limit=1).get("Items"):
        events_table.put_item(
            Item={
                "event_id": "EVT-001",
                "title": "Annual Tech Symposium 2026",
                "description": "Inter-college hackathon and technical paper presentation.",
                "category": "Technical",
                "college_id": "COL001",
                "organizer_id": "USR-001",
                "venue": "Main Auditorium",
                "event_date": "2026-12-28T10:00:00Z",
                "capacity": 200,
                "status": "PUBLISHED",
                "created_at": now,
            }
        )
        print(f"Seeded sample attributes into {EVENTS_TABLE}")

    if not registrations_table.scan(Limit=1).get("Items"):
        registrations_table.put_item(
            Item={
                "event_id": "EVT-001",
                "user_id": "USR-001",
                "registration_id": "REG-001",
                "student_id": "STU2026001",
                "status": "CONFIRMED",
                "registered_at": now,
            }
        )
        print(f"Seeded sample attributes into {REGISTRATIONS_TABLE}")


def setup_all_tables():
    users_table = create_users_table()
    events_table = create_events_table()
    registrations_table = create_registrations_table()
    seed_sample_items(users_table, events_table, registrations_table)


if __name__ == "__main__":
    setup_all_tables()
