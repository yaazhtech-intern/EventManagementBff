
from db import dynamodb


def create_users_table():

    existing_tables = [
        table.name for table in dynamodb.tables.all()
    ]

    if "Users" in existing_tables:
        print("Users table already exists")
        return

    table = dynamodb.create_table(
        TableName="Users",

        KeySchema=[
            {
                "AttributeName": "user_id",
                "KeyType": "HASH"
            }
        ],

        AttributeDefinitions=[
            {
                "AttributeName": "user_id",
                "AttributeType": "S"
            }
        ],

        BillingMode="PAY_PER_REQUEST"
    )

    table.wait_until_exists()

    print("Users table created successfully!")


if __name__ == "__main__":
    create_users_table()
