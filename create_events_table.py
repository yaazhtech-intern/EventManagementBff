from db import dynamodb


def create_events_table():
    """Create the DynamoDB Events table with CategoryIndex GSI if it does not exist."""
    existing_tables = [table.name for table in dynamodb.tables.all()]

    if "Events" in existing_tables:
        print("Events table already exists")
        return

    table = dynamodb.create_table(
        TableName="Events",
        KeySchema=[
            {
                "AttributeName": "event_id",
                "KeyType": "HASH",
            }
        ],
        AttributeDefinitions=[
            {
                "AttributeName": "event_id",
                "AttributeType": "S",
            },
            {
                "AttributeName": "category",
                "AttributeType": "S",
            },
            {
                "AttributeName": "date",
                "AttributeType": "S",
            },
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "CategoryIndex",
                "KeySchema": [
                    {
                        "AttributeName": "category",
                        "KeyType": "HASH",
                    },
                    {
                        "AttributeName": "date",
                        "KeyType": "RANGE",
                    },
                ],
                "Projection": {
                    "ProjectionType": "ALL",
                },
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )

    table.wait_until_exists()
    print("Events table created successfully!")


if __name__ == "__main__":
    create_events_table()
