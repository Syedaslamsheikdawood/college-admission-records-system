import boto3
dynamodb = boto3.resource("dynamodb", region_name="us-east-1")

def create_table_if_not_exists(table_name: str, partition_key: str, sort_key: str = None):
    existing_tables = [t.name for t in dynamodb.tables.all()]
    if table_name in existing_tables:
        print(f"'{table_name}' already exists, skipping.")
        return

    key_schema = [{"AttributeName": partition_key, "KeyType": "HASH"}]
    attribute_definitions = [{"AttributeName": partition_key, "AttributeType": "S"}]

    if sort_key:
        key_schema.append({"AttributeName": sort_key, "KeyType": "RANGE"})
        attribute_definitions.append({"AttributeName": sort_key, "AttributeType": "S"})

    table = dynamodb.create_table(
        TableName=table_name,
        KeySchema=key_schema,
        AttributeDefinitions=attribute_definitions,
        BillingMode="PAY_PER_REQUEST",
    )
    table.wait_until_exists()
    print(f"Created table '{table_name}' with key(s): {partition_key}" + (f", {sort_key}" if sort_key else ""))

if __name__ == "__main__":
    create_table_if_not_exists("College_Users", "username")
    create_table_if_not_exists("College_Applications", "application_id")
    create_table_if_not_exists("College_Courses", "course_id")
    create_table_if_not_exists("College_Grades", "grade_id")
    create_table_if_not_exists("College_Enrollments", "course_id", "student_username")
    print("All tables checked/created.")