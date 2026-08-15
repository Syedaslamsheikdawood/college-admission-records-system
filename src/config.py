from dotenv import load_dotenv
import os
import boto3

load_dotenv()
# boto3 will automatically pick up your AWS CLI credentials
# (same account, region us-east-1 -- no keys hardcoded here)
dynamodb = boto3.resource("dynamodb", region_name="us-east-1")

# Table references -- all prefixed with "College_" to avoid clashing
# with the Todo app's tables (Users, Todos, etc.) in the same account
users_table = dynamodb.Table("College_Users")
applications_table = dynamodb.Table("College_Applications")
courses_table = dynamodb.Table("College_Courses")
grades_table = dynamodb.Table("College_Grades")
enrollments_table = dynamodb.Table("College_Enrollments")

# JWT settings (same pattern as the Todo app)
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_MINUTES = 60